import { useQuery } from "@tanstack/react-query";
import {
  getOwnerCandidates,
  getPageOwner,
} from "@/features/page-details/services/owner-service";

export const PAGE_OWNER_KEY = "page-owner";
export const OWNER_CANDIDATES_KEY = "owner-candidates";

export function usePageOwnerQuery(pageId: string | undefined) {
  return useQuery({
    queryKey: [PAGE_OWNER_KEY, pageId],
    queryFn: () => getPageOwner(pageId!),
    enabled: !!pageId,
    staleTime: 30_000,
  });
}

export function useOwnerCandidatesQuery(
  pageId: string | undefined,
  query: string,
  enabled: boolean,
) {
  return useQuery({
    queryKey: [OWNER_CANDIDATES_KEY, pageId, query],
    queryFn: () => getOwnerCandidates(pageId!, query || undefined),
    enabled: enabled && !!pageId,
    staleTime: 60_000,
  });
}
