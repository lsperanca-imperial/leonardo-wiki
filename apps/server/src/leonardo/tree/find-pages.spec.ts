import { findPages, FindNode, splitFindPath } from './find-pages';

function node(
  pageId: string,
  title: string,
  parentPageId: string | null,
  extra: Partial<FindNode> = {},
): FindNode {
  return {
    pageId,
    title,
    sectioId: extra.sectioId ?? '',
    parentPageId,
    position: extra.position ?? pageId,
    listed: extra.listed ?? true,
  };
}

const tree: FindNode[] = [
  node('centre', 'Leonardo Centre', null, { sectioId: 'hub:leonardo-centre', position: 'a' }),
  node('labs', 'Labs', 'centre', { sectioId: 'hub:labs', position: 'a' }),
  node('lead', 'Leadership Lab', 'labs', { sectioId: 'programme:leadership-lab', position: 'b' }),
  node('chem', 'Chemical Lab', 'labs', { sectioId: 'programme:chemical-lab', position: 'a' }),
  node('people', 'People', 'centre', { sectioId: 'hub:people', position: 'b' }),
];

describe('findPages', () => {
  it('rejects a path that does not start with a space slug', () => {
    expect(() => splitFindPath('/')).toThrow('space slug');
    expect(() => splitFindPath('*')).toThrow('space slug');
  });

  it('lists the whole tree under a page, depth 0 is that page', () => {
    const { segments } = splitFindPath('general/Leonardo Centre/Labs');
    const all = findPages({ spaceSlug: 'general', nodes: tree, segments });
    expect(all.map((hit) => hit.path)).toEqual([
      'general/Leonardo Centre/Labs',
      'general/Leonardo Centre/Labs/Chemical Lab',
      'general/Leonardo Centre/Labs/Leadership Lab',
    ]);
    expect(all[0].depth).toBe(0);
    expect(all[1].depth).toBe(1);
    const only = findPages({ spaceSlug: 'general', nodes: tree, segments, depth: 0 });
    expect(only.map((hit) => hit.title)).toEqual(['Labs']);
  });

  it('starts at the root pages when the path is a space slug', () => {
    const roots = findPages({
      spaceSlug: 'general',
      nodes: tree,
      segments: [],
      depth: 0,
    });
    expect(roots.map((hit) => hit.title)).toEqual(['Leonardo Centre']);
    expect(roots[0].depth).toBe(0);
  });

  it('matches a shell glob in a path segment and in name', () => {
    const bySegment = findPages({
      spaceSlug: 'general',
      nodes: tree,
      segments: ['Leonardo Centre', 'Labs', '*Lab'],
      depth: 0,
    });
    expect(bySegment.map((hit) => hit.title)).toEqual(['Chemical Lab', 'Leadership Lab']);
    const byName = findPages({
      spaceSlug: 'general',
      nodes: tree,
      segments: ['Leonardo Centre', 'hub:labs'],
      name: 'C*',
    });
    expect(byName.map((hit) => hit.id)).toEqual(['programme:chemical-lab']);
  });

  it('keeps a hidden page in the path and out of the result', () => {
    const hidden = tree.map((item) =>
      item.pageId === 'labs' ? { ...item, listed: false } : item,
    );
    const hits = findPages({
      spaceSlug: 'general',
      nodes: hidden,
      segments: ['Leonardo Centre'],
      name: '*Lab',
    });
    expect(hits.map((hit) => hit.path)).toEqual([
      'general/Leonardo Centre/Labs/Chemical Lab',
      'general/Leonardo Centre/Labs/Leadership Lab',
    ]);
  });

  it('says when the path matches nothing', () => {
    expect(() =>
      findPages({
        spaceSlug: 'general',
        nodes: tree,
        segments: ['Missing'],
      }),
    ).toThrow('No such path');
  });
});
