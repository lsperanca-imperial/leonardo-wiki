import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { LeonardoErrorCode, leonardoBadRequest } from '../errors';
import { setSchemaCache } from '../ontology/schema-loader';
import { PageWriteService } from './page-write.service';

const person = {
  id: 'person:llohann',
  pageId: 'p-person',
  spaceId: 's',
  title: 'Llohann',
  slugId: 'llohann',
  properties: { id: 'person:llohann', type: 'Person' },
};
const event = {
  id: 'event:meeting',
  pageId: 'p-event',
  spaceId: 's',
  title: 'Meeting',
  slugId: 'meeting',
  properties: { id: 'event:meeting', type: 'Event' },
};
const hub = {
  id: 'hub:data-delivery',
  pageId: 'p-hub',
  spaceId: 's',
  title: 'Data Delivery',
  slugId: 'data-delivery',
  properties: { id: 'hub:data-delivery', type: 'Hub' },
};

const ownerUserId = '11111111-1111-4111-8111-111111111111';

function service() {
  const properties = {
    listDefinitions: async () => [],
    validateAgainstSchema: (incoming: Record<string, unknown>) => ({
      ...incoming,
    }),
    normalizeUserProperties: async (
      _workspaceId: string,
      props: Record<string, unknown>,
    ) => {
      if (!Object.prototype.hasOwnProperty.call(props, 'owner')) return props;
      const raw = props.owner;
      if (raw === null || raw === undefined || raw === '') return props;
      const value = String(raw);
      if (
        value === ownerUserId ||
        value === 'llohann@imperial.ac.uk'
      ) {
        return { ...props, owner: ownerUserId };
      }
      throw leonardoBadRequest(
        LeonardoErrorCode.OWNER_NOT_USER,
        'owner must be an active workspace account (user id or email)',
        { key: 'owner', value },
      );
    },
  };
  const refs = {
    assertIsPartOfChain: async () => undefined,
    assertExists: async () => person,
    findBySectioId: async (_ws: string, id: string) => {
      if (id === person.id) return person;
      if (id === event.id) return event;
      if (id === hub.id) return hub;
      return null;
    },
  };
  return new PageWriteService(properties as any, refs as any);
}

function codeOf(err: unknown): string | undefined {
  return (err as { response?: { code?: string } })?.response?.code;
}

const monday =
  'https://leonardo-centre.monday.com/boards/5030711294/pulses/2927082629';

describe('PageWriteService class gates', () => {
  const svc = service();

  beforeAll(() => {
    const schema = readFileSync(
      join(process.cwd(), '../../docs/leonardo/schema.yaml'),
      'utf8',
    );
    setSchemaCache(schema);
  });

  it('requires email and an external reference on a Person', async () => {
    await expect(
      svc.prepareMarkdownWrite(
        {} as any,
        'w',
        `---\ntype: Person\nid: person:ada\nisPartOf: hub:data-delivery\n---\n`,
      ),
    ).rejects.toMatchObject({
      response: { code: LeonardoErrorCode.PERSON_CONTACT_REQUIRED },
    });

    const ok = await svc.prepareMarkdownWrite(
      {} as any,
      'w',
      `---
type: Person
id: person:ada
isPartOf: hub:data-delivery
email: ada@imperial.ac.uk
externalRefs:
  - https://leonardo-centre.monday.com/users/1
---
`,
    );
    expect(ok.properties.email).toBe('ada@imperial.ac.uk');
    expect(ok.properties.externalRefs).toEqual([
      'https://leonardo-centre.monday.com/users/1',
    ]);
  });

  it('requires a workspace-account owner and a Monday ref on a Task', async () => {
    await expect(
      svc.prepareMarkdownWrite(
        {} as any,
        'w',
        `---\ntype: Task\nid: task:x\nisPartOf: hub:data-delivery\n---\n`,
      ),
    ).rejects.toMatchObject({
      response: { code: LeonardoErrorCode.OWNER_REQUIRED },
    });

    await expect(
      svc.prepareMarkdownWrite(
        {} as any,
        'w',
        `---\ntype: Task\nid: task:x\nisPartOf: hub:data-delivery\nowner: ${ownerUserId}\n---\n`,
      ),
    ).rejects.toMatchObject({
      response: { code: LeonardoErrorCode.TASK_REF_REQUIRED },
    });

    const ok = await svc.prepareMarkdownWrite(
      {} as any,
      'w',
      `---
type: Task
id: task:x
isPartOf: hub:data-delivery
owner: ${ownerUserId}
externalRefs:
  - ${monday}
---
Body
`,
    );
    expect(ok.kind).toBe('log');
    expect(ok.properties.owner).toBe(ownerUserId);
    expect(ok.properties.externalRefs).toEqual([monday]);
  });

  it('refuses status and dates on a Task', async () => {
    await expect(
      svc.prepareMarkdownWrite(
        {} as any,
        'w',
        `---
type: Task
id: task:x
isPartOf: hub:data-delivery
owner: ${ownerUserId}
status: Working
externalRefs:
  - ${monday}
---
`,
      ),
    ).rejects.toMatchObject({
      response: { code: LeonardoErrorCode.INVALID_PROPERTY_VALUE },
    });
  });

  it('refuses an owner that is not a workspace account', async () => {
    await expect(
      svc.prepareMarkdownWrite(
        {} as any,
        'w',
        `---
type: Reference
id: reference:x
isPartOf: hub:data-delivery
owner: hub:data-delivery
---
`,
      ),
    ).rejects.toMatchObject({
      response: { code: LeonardoErrorCode.OWNER_NOT_USER },
    });
  });

  it('grounds a Decision on an Event or one reference', async () => {
    await expect(
      svc.prepareMarkdownWrite(
        {} as any,
        'w',
        `---\ntype: Decision\nid: decision:x\nisPartOf: hub:data-delivery\nowner: ${ownerUserId}\n---\n`,
      ),
    ).rejects.toMatchObject({
      response: { code: LeonardoErrorCode.DECISION_GROUNDING_REQUIRED },
    });

    const ok = await svc.prepareMarkdownWrite(
      {} as any,
      'w',
      `---
type: Decision
id: decision:x
isPartOf: hub:data-delivery
owner: ${ownerUserId}
isAbout:
  - event:meeting
---
`,
    );
    expect(ok.kind).toBe('decision');
  });

  it('rewrites a retired class and folds mondayItem into externalRefs', async () => {
    const prepared = await svc.prepareMarkdownWrite(
      {} as any,
      'w',
      `---
type: Determination
id: decision:old
isPartOf: hub:data-delivery
owner: ${ownerUserId}
mondayItem:
  - ${monday}
isAbout:
  - event:meeting
---
`,
    );
    expect(prepared.properties.type).toBe('Decision');
    expect(prepared.properties.mondayItem).toBeUndefined();
    expect(prepared.properties.externalRefs).toEqual([monday]);
    expect(prepared.warnings.join(' ')).toMatch(/rewritten to Decision/);
  });

  it('rejects a Monday URL that is not an item link', async () => {
    try {
      await svc.prepareMarkdownWrite(
        {} as any,
        'w',
        `---
type: Reference
id: reference:x
isPartOf: hub:data-delivery
externalRefs:
  - https://leonardo-centre.monday.com/boards/1
---
`,
      );
      throw new Error('expected refusal');
    } catch (err) {
      expect(codeOf(err)).toBe(LeonardoErrorCode.INVALID_MONDAY_ITEM);
    }
  });

  it('refuses a page with no id', async () => {
    await expect(
      svc.prepareMarkdownWrite(
        {} as any,
        'w',
        `---\ntype: Event\nisPartOf: hub:data-delivery\n---\n`,
      ),
    ).rejects.toMatchObject({
      response: { code: LeonardoErrorCode.EMPTY_PROPERTIES },
    });
  });

  it('refuses a non-Hub root', async () => {
    await expect(
      svc.prepareMarkdownWrite(
        {} as any,
        'w',
        `---\ntype: Reference\nid: reference:orphan\n---\n`,
      ),
    ).rejects.toMatchObject({
      response: { code: LeonardoErrorCode.ROOT_NOT_HUB },
    });
  });
});
