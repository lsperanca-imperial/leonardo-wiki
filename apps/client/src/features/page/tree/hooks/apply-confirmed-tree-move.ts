import type { Getter, Setter } from "jotai";
import { treeDataAtom } from "@/features/page/tree/atoms/tree-data-atom.ts";
import { treeModel } from "@/features/page/tree/model/tree-model";
import { SpaceTreeNode } from "@/features/page/tree/types.ts";
import {
  spaceRoots,
  updateSpaceRoots,
} from "@/features/page/tree/utils/utils.ts";
import { IPage } from "@/features/page/types/page.types.ts";
import { updateCacheOnMovePage } from "@/features/page/queries/page-query.ts";
import { WebSocketEvent } from "@/features/websocket/types";

export type ConfirmedTreeMove = {
  pageId: string;
  spaceId: string;
  oldParentPageId: string | null;
  parentPageId: string | null;
  position: string;
};

type EmitFn = (input: WebSocketEvent) => void;

/**
 * Apply a server-confirmed reparent (e.g. after Part of / isPartOf save)
 * to the sidebar atom, React Query caches, and other clients via websocket.
 */
export function applyConfirmedTreeMove(
  get: Getter,
  set: Setter,
  emit: EmitFn,
  move: ConfirmedTreeMove,
): void {
  const { spaceId, pageId, parentPageId, position } = move;
  const before = spaceRoots(get(treeDataAtom), spaceId);
  const source = treeModel.find(before, pageId) as SpaceTreeNode | null;
  if (!source) {
    // Page not loaded in this sidebar; still refresh sibling caches if present.
    updateCacheOnMovePage(
      spaceId,
      pageId,
      move.oldParentPageId,
      parentPageId,
      {
        id: pageId,
        position,
        spaceId,
        parentPageId,
      },
    );
    return;
  }

  const oldParentId = source.parentPageId ?? move.oldParentPageId ?? null;
  let index = 0;

  set(treeDataAtom, (prev) =>
    updateSpaceRoots(prev, spaceId, (roots) => {
      if (parentPageId !== null && !treeModel.find(roots, parentPageId)) {
        return treeModel.remove(roots, pageId);
      }

      if (parentPageId === null) {
        const wasRoot = (source.parentPageId ?? null) === null;
        index = wasRoot ? Math.max(roots.length - 1, 0) : roots.length;
      } else {
        const parent = treeModel.find(roots, parentPageId)!;
        const kids = parent.children ?? [];
        const alreadyChild = kids.some((c) => c.id === pageId);
        index = alreadyChild ? Math.max(kids.length - 1, 0) : kids.length;
      }

      const placed = treeModel.place(roots, pageId, {
        parentId: parentPageId,
        index,
      });
      if (placed === roots) {
        return treeModel.remove(roots, pageId);
      }

      let next = treeModel.update(placed, pageId, {
        position,
        parentPageId,
      } as Partial<SpaceTreeNode>);

      if (oldParentId) {
        const oldParent = treeModel.find(next, oldParentId);
        if (!oldParent?.children?.length) {
          next = treeModel.update(next, oldParentId, {
            hasChildren: false,
          } as Partial<SpaceTreeNode>);
        }
      }
      if (parentPageId) {
        next = treeModel.update(next, parentPageId, {
          hasChildren: true,
        } as Partial<SpaceTreeNode>);
      }

      return next;
    }),
  );

  const pageData: Partial<IPage> = {
    id: source.id,
    slugId: source.slugId,
    title: source.name,
    icon: source.icon,
    position,
    spaceId: source.spaceId,
    parentPageId,
    hasChildren: source.hasChildren,
  };

  updateCacheOnMovePage(
    spaceId,
    pageId,
    oldParentId,
    parentPageId,
    pageData,
  );

  setTimeout(() => {
    emit({
      operation: "moveTreeNode",
      spaceId,
      payload: {
        id: pageId,
        // Root moves use null; socket handlers treat parentId as string | null.
        parentId: parentPageId as string,
        oldParentId,
        index,
        position,
        pageData,
      },
    });
  }, 50);
}
