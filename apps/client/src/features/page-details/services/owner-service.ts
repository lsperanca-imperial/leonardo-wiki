import api from "@/lib/api-client";

export type OwnerUserRef = {
  id: string;
  name: string;
  email: string | null;
  avatarUrl: string | null;
};

export type PageOwnerInfo = {
  owner: OwnerUserRef | null;
  ownerId: string | null;
  ownerInheritedFrom: string | null;
};

export async function getPageOwner(pageId: string): Promise<PageOwnerInfo> {
  const res = await api.post<PageOwnerInfo>("/pages/owner", { pageId });
  return res.data;
}

export async function getOwnerCandidates(
  pageId: string,
  query?: string,
): Promise<OwnerUserRef[]> {
  const res = await api.post<OwnerUserRef[]>("/pages/owner/candidates", {
    pageId,
    query,
  });
  return res.data;
}
