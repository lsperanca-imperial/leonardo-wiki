import { PropertyService } from './property.service';
import { PropertyDefinition } from './property.types';
import { BadRequestException } from '@nestjs/common';
import { LeonardoErrorCode } from '../errors';

function svc() {
  return new PropertyService(
    null as any,
    null as any,
    null as any,
    null as any,
    null as any,
    null as any,
    null as any,
    null as any,
    null as any,
    null as any,
  );
}

const kindDef: PropertyDefinition = {
  id: '1',
  workspaceId: 'w',
  key: 'kind',
  label: 'Kind',
  type: 'text',
  required: false,
  sortOrder: 0,
  options: ['page', 'decision', 'log'],
};

const tagsDef: PropertyDefinition = {
  id: '2',
  workspaceId: 'w',
  key: 'tags',
  label: 'Tags',
  type: 'text[]',
  required: false,
  sortOrder: 1,
  options: ['a', 'b'],
};

const typeDef: PropertyDefinition = {
  id: '3',
  workspaceId: 'w',
  key: 'type',
  label: 'Class',
  type: 'text',
  required: true,
  sortOrder: 0,
  options: ['Reference', 'Skill', 'Hub'],
};

const idDef: PropertyDefinition = {
  id: '4',
  workspaceId: 'w',
  key: 'id',
  label: 'Id',
  type: 'id',
  required: true,
  sortOrder: 1,
  options: null,
};

describe('property options validation', () => {
  it('rejects text value outside options', () => {
    const s = svc();
    expect(() =>
      s.validateAgainstSchema({ kind: 'concept' }, [kindDef], {}, true),
    ).toThrow(BadRequestException);
    try {
      s.validateAgainstSchema({ kind: 'concept' }, [kindDef], {}, true);
    } catch (e: any) {
      expect(e.getResponse().details.allowed).toEqual([
        'page',
        'decision',
        'log',
      ]);
    }
  });

  it('accepts text value in options', () => {
    const s = svc();
    const next = s.validateAgainstSchema(
      { kind: 'decision' },
      [kindDef],
      {},
      true,
    );
    expect(next.kind).toBe('decision');
  });

  it('rejects text[] item outside options', () => {
    const s = svc();
    expect(() =>
      s.validateAgainstSchema({ tags: ['a', 'z'] }, [tagsDef], {}, true),
    ).toThrow(BadRequestException);
  });

  it('accepts text[] items in options', () => {
    const s = svc();
    const next = s.validateAgainstSchema(
      { tags: ['a', 'b'] },
      [tagsDef],
      {},
      true,
    );
    expect(next.tags).toEqual(['a', 'b']);
  });
});

describe('progressive required fields on merge', () => {
  const defs = [typeDef, idDef];

  it('merge type alone into empty properties succeeds', () => {
    const s = svc();
    const next = s.validateAgainstSchema(
      { type: 'Reference' },
      defs,
      {},
      true,
    );
    expect(next.type).toBe('Reference');
    expect(next.id).toBeUndefined();
  });

  it('merge id alone into empty properties succeeds', () => {
    const s = svc();
    const next = s.validateAgainstSchema(
      { id: 'reference:foo' },
      defs,
      {},
      true,
    );
    expect(next.id).toBe('reference:foo');
    expect(next.type).toBeUndefined();
  });

  it('merge clearing a required key in the patch fails CARDINALITY', () => {
    const s = svc();
    expect(() =>
      s.validateAgainstSchema(
        { type: '' },
        defs,
        { type: 'Reference', id: 'reference:foo' },
        true,
      ),
    ).toThrow(BadRequestException);
    try {
      s.validateAgainstSchema(
        { type: '' },
        defs,
        { type: 'Reference', id: 'reference:foo' },
        true,
      );
    } catch (e: any) {
      expect(e.getResponse().code).toBe(LeonardoErrorCode.CARDINALITY);
      expect(e.getResponse().details.key).toBe('type');
    }
  });

  it('full replace with only type and no id fails CARDINALITY', () => {
    const s = svc();
    expect(() =>
      s.validateAgainstSchema({ type: 'Reference' }, defs, {}, false),
    ).toThrow(BadRequestException);
    try {
      s.validateAgainstSchema({ type: 'Reference' }, defs, {}, false);
    } catch (e: any) {
      expect(e.getResponse().code).toBe(LeonardoErrorCode.CARDINALITY);
      expect(e.getResponse().details.key).toBe('id');
    }
  });
});
