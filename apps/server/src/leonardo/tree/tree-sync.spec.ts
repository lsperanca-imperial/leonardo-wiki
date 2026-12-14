import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { LeonardoErrorCode } from '../errors';
import { setSchemaCache } from '../ontology/schema-loader';
import { TreeSyncService } from './tree-sync.service';

const SPACE = 'space-a';
const OTHER_SPACE = 'space-b';
const WS = 'ws-1';

const page = {
  id: 'page-child',
  spaceId: SPACE,
  workspaceId: WS,
  parentPageId: 'page-old-parent',
};

const oldParent = {
  id: 'page-old-parent',
  spaceId: SPACE,
  title: 'Old',
  slugId: 'old',
  properties: { id: 'hub:old', type: 'Hub' },
};

const newParent = {
  id: 'page-new-parent',
  spaceId: SPACE,
  title: 'New',
  slugId: 'new',
  deletedAt: null,
  properties: { id: 'hub:new', type: 'Hub' },
};

const crossHub = {
  id: 'page-cross-hub',
  spaceId: OTHER_SPACE,
  title: 'Data Lab',
  slugId: 'data-lab',
  properties: { id: 'hub:data-lab', type: 'Hub' },
};

const crossProject = {
  id: 'page-cross-project',
  spaceId: OTHER_SPACE,
  title: 'Elsewhere',
  slugId: 'elsewhere',
  properties: { id: 'project:elsewhere', type: 'Project' },
};

const descendant = {
  id: 'page-descendant',
  spaceId: SPACE,
  title: 'Desc',
  slugId: 'desc',
  deletedAt: null,
  properties: { id: 'reference:desc', type: 'Reference' },
};

function makeService(opts?: {
  isDescendant?: boolean;
  lastPosition?: string | null;
}) {
  const updates: Array<Record<string, unknown>> = [];
  const pageRepo = {
    findById: jest.fn(async (id: string) => {
      if (id === newParent.id) return newParent;
      if (id === descendant.id) return descendant;
      if (id === page.id) return { ...page, deletedAt: null };
      return null;
    }),
    isPageDescendant: jest.fn(async () => opts?.isDescendant ?? false),
    updatePage: jest.fn(async (patch: Record<string, unknown>, id: string) => {
      updates.push({ ...patch, id });
    }),
  };

  const refs = {
    findBySectioId: jest.fn(async (_ws: string, sid: string) => {
      const map: Record<string, unknown> = {
        'hub:old': {
          id: 'hub:old',
          pageId: oldParent.id,
          spaceId: SPACE,
          properties: oldParent.properties,
        },
        'hub:new': {
          id: 'hub:new',
          pageId: newParent.id,
          spaceId: SPACE,
          properties: newParent.properties,
        },
        'hub:data-lab': {
          id: 'hub:data-lab',
          pageId: crossHub.id,
          spaceId: OTHER_SPACE,
          properties: crossHub.properties,
        },
        'project:elsewhere': {
          id: 'project:elsewhere',
          pageId: crossProject.id,
          spaceId: OTHER_SPACE,
          properties: crossProject.properties,
        },
        'reference:desc': {
          id: 'reference:desc',
          pageId: descendant.id,
          spaceId: SPACE,
          properties: descendant.properties,
        },
        'reference:self': {
          id: 'reference:self',
          pageId: page.id,
          spaceId: SPACE,
          properties: { id: 'reference:self', type: 'Reference' },
        },
      };
      return map[sid] ?? null;
    }),
  };

  const last =
    opts?.lastPosition === null
      ? undefined
      : { position: opts?.lastPosition ?? 'a0' };

  const db = {
    selectFrom: () => {
      const q: any = {
        select: () => q,
        where: () => q,
        orderBy: () => q,
        limit: () => q,
        executeTakeFirst: async () => last,
        // suggestParents on MISSING_PARENT
        execute: async () => [],
      };
      return q;
    },
  };

  const svc = new TreeSyncService(db as any, refs as any, pageRepo as any);
  return { svc, pageRepo, refs, updates };
}

describe('TreeSyncService.syncParentFromIsPartOf', () => {
  beforeAll(() => {
    const schema = readFileSync(
      join(process.cwd(), '../../docs/leonardo/schema.yaml'),
      'utf8',
    );
    setSchemaCache(schema);
  });

  it('moves parentPageId when isPartOf names a same-space page', async () => {
    const { svc, pageRepo, updates } = makeService({ lastPosition: 'a0' });
    const move = await svc.syncParentFromIsPartOf(
      page,
      {
        id: 'reference:self',
        type: 'Reference',
        isPartOf: 'hub:old',
      },
      {
        id: 'reference:self',
        type: 'Reference',
        isPartOf: 'hub:new',
      },
    );

    expect(move).toMatchObject({
      pageId: page.id,
      spaceId: SPACE,
      oldParentPageId: page.parentPageId,
      parentPageId: newParent.id,
    });
    expect(move?.position).toEqual(expect.any(String));
    expect(pageRepo.updatePage).toHaveBeenCalledWith(
      expect.objectContaining({
        parentPageId: newParent.id,
        position: move!.position,
      }),
      page.id,
      undefined,
    );
    expect(updates).toHaveLength(1);
  });

  it('is a no-op when isPartOf is unchanged', async () => {
    const { svc, pageRepo } = makeService();
    const move = await svc.syncParentFromIsPartOf(
      page,
      { type: 'Reference', isPartOf: 'hub:old' },
      { type: 'Reference', isPartOf: 'hub:old' },
    );
    expect(move).toBeNull();
    expect(pageRepo.updatePage).not.toHaveBeenCalled();
  });

  it('is a no-op when the resolved parent already matches', async () => {
    const { svc, pageRepo } = makeService();
    const move = await svc.syncParentFromIsPartOf(
      { ...page, parentPageId: newParent.id },
      { type: 'Reference', isPartOf: 'hub:old' },
      { type: 'Reference', isPartOf: 'hub:new' },
    );
    expect(move).toBeNull();
    expect(pageRepo.updatePage).not.toHaveBeenCalled();
  });

  it('rejects an unknown isPartOf target without writing', async () => {
    const { svc, pageRepo } = makeService();
    await expect(
      svc.syncParentFromIsPartOf(
        page,
        { type: 'Reference', isPartOf: 'hub:old' },
        { type: 'Reference', isPartOf: 'hub:missing' },
      ),
    ).rejects.toMatchObject({
      response: { code: LeonardoErrorCode.MISSING_PARENT },
    });
    expect(pageRepo.updatePage).not.toHaveBeenCalled();
  });

  it('rejects clearing isPartOf on a non-Hub', async () => {
    const { svc, pageRepo } = makeService();
    await expect(
      svc.syncParentFromIsPartOf(
        page,
        { type: 'Reference', isPartOf: 'hub:old' },
        { type: 'Reference' },
      ),
    ).rejects.toMatchObject({
      response: { code: LeonardoErrorCode.ROOT_NOT_HUB },
    });
    expect(pageRepo.updatePage).not.toHaveBeenCalled();
  });

  it('clears parentPageId when a Hub drops isPartOf', async () => {
    const { svc } = makeService({ lastPosition: null });
    const move = await svc.syncParentFromIsPartOf(
      { ...page, parentPageId: oldParent.id },
      { id: 'hub:child', type: 'Hub', isPartOf: 'hub:old' },
      { id: 'hub:child', type: 'Hub' },
    );
    expect(move).toMatchObject({
      parentPageId: null,
      oldParentPageId: oldParent.id,
    });
  });

  it('rejects a self isPartOf', async () => {
    const { svc, pageRepo } = makeService();
    await expect(
      svc.syncParentFromIsPartOf(
        page,
        { id: 'reference:self', type: 'Reference', isPartOf: 'hub:old' },
        {
          id: 'reference:self',
          type: 'Reference',
          isPartOf: 'reference:self',
        },
      ),
    ).rejects.toMatchObject({
      response: { code: LeonardoErrorCode.CYCLE },
    });
    expect(pageRepo.updatePage).not.toHaveBeenCalled();
  });

  it('rejects moving under a descendant', async () => {
    const { svc, pageRepo } = makeService({ isDescendant: true });
    await expect(
      svc.syncParentFromIsPartOf(
        page,
        { type: 'Reference', isPartOf: 'hub:old' },
        { type: 'Reference', isPartOf: 'reference:desc' },
      ),
    ).rejects.toMatchObject({
      response: { code: LeonardoErrorCode.CYCLE },
    });
    expect(pageRepo.updatePage).not.toHaveBeenCalled();
  });

  it('rejects cross-space isPartOf for a non-Hub', async () => {
    const { svc, pageRepo } = makeService();
    await expect(
      svc.syncParentFromIsPartOf(
        page,
        { type: 'Reference', isPartOf: 'hub:old' },
        { type: 'Reference', isPartOf: 'project:elsewhere' },
      ),
    ).rejects.toMatchObject({
      response: { code: LeonardoErrorCode.CROSS_SPACE_PARENT },
    });
    expect(pageRepo.updatePage).not.toHaveBeenCalled();
  });

  it('keeps a Hub as root for cross-space Hub isPartOf and moves if nested', async () => {
    const { svc } = makeService({ lastPosition: null });
    const move = await svc.syncParentFromIsPartOf(
      { ...page, parentPageId: oldParent.id },
      { id: 'hub:child', type: 'Hub', isPartOf: 'hub:old' },
      { id: 'hub:child', type: 'Hub', isPartOf: 'hub:data-lab' },
    );
    expect(move).toMatchObject({
      parentPageId: null,
      oldParentPageId: oldParent.id,
    });
  });

  it('does not move an already-root Hub with cross-space Hub isPartOf', async () => {
    const { svc, pageRepo } = makeService();
    const move = await svc.syncParentFromIsPartOf(
      { ...page, parentPageId: null },
      { id: 'hub:child', type: 'Hub' },
      { id: 'hub:child', type: 'Hub', isPartOf: 'hub:data-lab' },
    );
    expect(move).toBeNull();
    expect(pageRepo.updatePage).not.toHaveBeenCalled();
  });
});

describe('TreeSyncService.setIsPartOfFromParent', () => {
  beforeAll(() => {
    const schema = readFileSync(
      join(process.cwd(), '../../docs/leonardo/schema.yaml'),
      'utf8',
    );
    setSchemaCache(schema);
  });

  it('writes properties via raw SQL and does not call pageRepo.updatePage', async () => {
    const propertyWrites: unknown[] = [];
    let selectCalls = 0;

    const pageRepo = {
      findById: jest.fn(),
      isPageDescendant: jest.fn(),
      updatePage: jest.fn(),
    };
    const refs = {
      findBySectioId: jest.fn(),
    };

    const db = {
      selectFrom: () => {
        const q: any = {
          select: () => q,
          where: () => q,
          executeTakeFirst: async () => {
            selectCalls += 1;
            if (selectCalls === 1) {
              return {
                id: page.id,
                workspaceId: WS,
                spaceId: SPACE,
                properties: {
                  id: 'reference:self',
                  type: 'Reference',
                  isPartOf: 'hub:old',
                },
              };
            }
            return {
              id: newParent.id,
              properties: newParent.properties,
            };
          },
        };
        return q;
      },
      updateTable: () => {
        const q: any = {
          set: (patch: { properties: unknown }) => {
            propertyWrites.push(patch.properties);
            return q;
          },
          where: () => q,
          execute: async () => undefined,
        };
        return q;
      },
    };

    const svc = new TreeSyncService(db as any, refs as any, pageRepo as any);
    await svc.setIsPartOfFromParent(page.id, newParent.id);

    expect(propertyWrites).toHaveLength(1);
    expect((propertyWrites[0] as any).isPartOf).toBe('hub:new');
    // Reverse sync must not re-enter the forward move path.
    expect(pageRepo.updatePage).not.toHaveBeenCalled();
  });
});
