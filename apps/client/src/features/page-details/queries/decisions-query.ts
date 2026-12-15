import { useQuery } from "@tanstack/react-query";
import api from "@/lib/api-client";

export type DecisionItem = {
  id: string;
  title: string | null;
  slugId: string;
  icon?: string | null;
  space?: { slug?: string; name?: string };
};

export const PAGE_DECISIONS_KEY = "page-decisions";

export function usePageDecisionsQuery(aboutId: string | undefined) {
  return useQuery({
    queryKey: [PAGE_DECISIONS_KEY, aboutId],
    queryFn: async () => {
      const res = await api.post<{ items: DecisionItem[] }>("/pages/query", {
        filters: [{ key: "isAbout", op: "contains", value: aboutId }],
        kinds: ["decision"],
        limit: 50,
      });
      return res.data.items ?? [];
    },
    enabled: !!aboutId,
    staleTime: 30_000,
  });
}
