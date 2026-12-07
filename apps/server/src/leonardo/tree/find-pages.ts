// Linux find for the page tree. Patterns are shell globs (* ? []), not regular expressions.

export type FindNode = {
  pageId: string;
  title: string;
  sectioId: string;
  parentPageId: string | null;
  position: string;
  /** Included in the walk. Omitted from the result when false. */
  listed: boolean;
};

export type FindHit = {
  path: string;
  pageId: string;
  title: string;
  id: string;
  position: string;
  depth: number;
};

export function splitFindPath(path: string): { space: string; segments: string[] } {
  const parts = path.split('/').filter((part) => part.length > 0);
  if (parts.length === 0 || hasGlob(parts[0])) {
    throw new Error('path starts with a space slug');
  }
  return { space: parts[0], segments: parts.slice(1) };
}

export function findPages(input: {
  spaceSlug: string;
  nodes: FindNode[];
  segments: string[];
  name?: string;
  depth?: number;
}): FindHit[] {
  const children = new Map<string | null, FindNode[]>();
  for (const node of input.nodes) {
    const key = node.parentPageId;
    const list = children.get(key) ?? [];
    list.push(node);
    children.set(key, list);
  }
  for (const list of children.values()) {
    list.sort((a, b) =>
      a.position < b.position ? -1 : a.position > b.position ? 1 : a.pageId < b.pageId ? -1 : 1,
    );
  }
  const kids = (id: string | null) => children.get(id) ?? [];

  let frontier: FindNode[][] = kids(null).map((node) => [node]);
  for (let i = 0; i < input.segments.length; i++) {
    const segment = input.segments[i];
    frontier = frontier.filter((chain) => segmentMatches(segment, chain[chain.length - 1]));
    if (i < input.segments.length - 1) {
      frontier = frontier.flatMap((chain) =>
        kids(chain[chain.length - 1].pageId).map((child) => [...chain, child]),
      );
    }
  }
  if (input.segments.length > 0 && frontier.length === 0) {
    throw new Error('No such path');
  }

  const hits: FindHit[] = [];
  const seen = new Set<string>();
  const visit = (chain: FindNode[], depth: number) => {
    if (input.depth !== undefined && depth > input.depth) return;
    const node = chain[chain.length - 1];
    if (node.listed && !seen.has(node.pageId) && nameMatches(input.name, node.title)) {
      seen.add(node.pageId);
      hits.push({
        path: [input.spaceSlug, ...chain.map(segmentOf)].join('/'),
        pageId: node.pageId,
        title: node.title,
        id: node.sectioId,
        position: node.position,
        depth,
      });
    }
    if (input.depth !== undefined && depth === input.depth) return;
    for (const child of kids(node.pageId)) {
      visit([...chain, child], depth + 1);
    }
  };
  for (const chain of frontier) visit(chain, 0);
  return hits;
}

function segmentOf(node: FindNode): string {
  if (node.title.includes('/')) return node.sectioId || node.pageId;
  return node.title;
}

function segmentMatches(segment: string, node: FindNode): boolean {
  return matches(segment, node.title) || (node.sectioId !== '' && matches(segment, node.sectioId));
}

function nameMatches(name: string | undefined, title: string): boolean {
  if (!name) return true;
  return matches(name, title);
}

function matches(pattern: string, value: string): boolean {
  if (!hasGlob(pattern)) return unescapeGlob(pattern) === value;
  return globToRegExp(pattern).test(value);
}

function hasGlob(pattern: string): boolean {
  for (let i = 0; i < pattern.length; i++) {
    if (pattern[i] === '\\') {
      i += 1;
      continue;
    }
    if (pattern[i] === '*' || pattern[i] === '?' || pattern[i] === '[') return true;
  }
  return false;
}

function unescapeGlob(pattern: string): string {
  let out = '';
  for (let i = 0; i < pattern.length; i++) {
    if (pattern[i] === '\\' && i + 1 < pattern.length) {
      out += pattern[(i += 1)];
      continue;
    }
    out += pattern[i];
  }
  return out;
}

function globToRegExp(pattern: string): RegExp {
  let out = '^';
  for (let i = 0; i < pattern.length; i++) {
    const char = pattern[i];
    if (char === '\\' && i + 1 < pattern.length) {
      out += escapeRegExp(pattern[(i += 1)]);
      continue;
    }
    if (char === '*') {
      out += '.*';
      continue;
    }
    if (char === '?') {
      out += '.';
      continue;
    }
    if (char === '[') {
      const end = pattern.indexOf(']', i + 1);
      if (end < 0) {
        out += '\\[';
        continue;
      }
      let body = pattern.slice(i + 1, end);
      if (body.startsWith('!')) body = `^${body.slice(1)}`;
      out += `[${body}]`;
      i = end;
      continue;
    }
    out += escapeRegExp(char);
  }
  return new RegExp(`${out}$`);
}

function escapeRegExp(char: string): string {
  return /[\\.+^$()|{}]/.test(char) ? `\\${char}` : char;
}
