import {
  clausesMention,
  hasNonDefaultKinds,
  matchesKind,
  normalizeKinds,
} from './kind-scope';

describe('kind filters', () => {
  it('keeps ordinary pages and leaves decisions and logs out by default', () => {
    expect(matchesKind(null, ['page'])).toBe(true);
    expect(matchesKind('Reference', ['page'])).toBe(true);
    expect(matchesKind('Decision', ['page'])).toBe(false);
    expect(matchesKind('Determination', ['page'])).toBe(false);
    expect(matchesKind('Event', ['page'])).toBe(false);
    expect(matchesKind('Task', ['page'])).toBe(false);
  });

  it('returns a kind only when it was asked for', () => {
    expect(matchesKind('Decision', ['decision'])).toBe(true);
    expect(matchesKind('Reference', ['decision'])).toBe(false);
    expect(matchesKind('Event', ['page', 'log'])).toBe(true);
    expect(matchesKind('Decision', [])).toBe(false);
  });

  it('does not add the default when the caller already filtered on that key', () => {
    expect(clausesMention([{ key: 'type' }], 'kind')).toBe(false);
    expect(clausesMention([{ any: [{ key: 'kind' }] }], 'kind')).toBe(true);
    expect(normalizeKinds(undefined)).toEqual(['page']);
  });

  it('detects non-default kinds for empty-query browse', () => {
    expect(hasNonDefaultKinds(undefined)).toBe(false);
    expect(hasNonDefaultKinds(['page'])).toBe(false);
    expect(hasNonDefaultKinds(['decision'])).toBe(true);
    expect(hasNonDefaultKinds(['log'])).toBe(true);
    expect(hasNonDefaultKinds(['page', 'decision', 'log'])).toBe(true);
  });
});
