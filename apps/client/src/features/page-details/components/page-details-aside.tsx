import { useState } from "react";
import {
  Divider,
  Group,
  Select,
  Skeleton,
  Stack,
  Text,
  Tooltip,
  UnstyledButton,
} from "@mantine/core";
import { IconChevronRight } from "@tabler/icons-react";
import { useDisclosure, useDebouncedValue } from "@mantine/hooks";
import { useAtomValue } from "jotai";
import { useQueryClient } from "@tanstack/react-query";
import { useParams } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { extractPageSlugId } from "@/lib";
import { usePageQuery } from "@/features/page/queries/page-query.ts";
import { useGetSpaceBySlugQuery } from "@/features/space/queries/space-query.ts";
import { pageEditorAtom } from "@/features/editor/atoms/editor-atoms.ts";
import { useBacklinksCountQuery } from "@/features/page-details/queries/backlinks-query.ts";
import {
  PAGE_OWNER_KEY,
  useOwnerCandidatesQuery,
  usePageOwnerQuery,
} from "@/features/page-details/queries/owner-query";
import { usePageDecisionsQuery } from "@/features/page-details/queries/decisions-query";
import { BacklinksModal } from "./backlinks-modal";
import { DecisionsModal } from "./decisions-modal";
import { formattedDate } from "@/lib/time.ts";
import { useTimeAgo } from "@/hooks/use-time-ago.tsx";
import { CustomAvatar } from "@/components/ui/custom-avatar.tsx";
import { LabelsSection } from "@/features/label/components/labels-section.tsx";
import { AgentBadge } from "@/leonardo/agents/AgentBadge";
import { isAgentEmail } from "@/leonardo/agents/is-agent-user";
import { usePageVerificationInfo } from "@/lt4/page-verification/queries";
import { useHasFeature } from "@/lt4/hooks/use-feature";
import { Feature } from "@/lt4/features";
import { setPageProperties } from "@/leonardo/properties/property-service";

export function PageDetailsAside() {
  const { pageSlug, spaceSlug } = useParams();
  const slugId = extractPageSlugId(pageSlug);
  const { data: page } = usePageQuery({
    pageId: slugId,
  });
  const { data: space } = useGetSpaceBySlugQuery(spaceSlug);
  const pageEditor = useAtomValue(pageEditorAtom);
  const { data: counts, isLoading: countsLoading } = useBacklinksCountQuery(
    page?.id,
  );
  const [backlinksOpened, { open: openBacklinks, close: closeBacklinks }] =
    useDisclosure(false);
  const [decisionsOpened, { open: openDecisions, close: closeDecisions }] =
    useDisclosure(false);
  const verificationEnabled = useHasFeature(Feature.PAGE_VERIFICATION);
  const { data: verificationInfo } = usePageVerificationInfo(
    verificationEnabled ? page?.id : undefined,
  );
  const aboutId =
    typeof page?.properties?.id === "string" ? page.properties.id : "";
  const { data: decisions, isLoading: decisionsLoading } =
    usePageDecisionsQuery(aboutId || undefined);
  const { data: ownerInfo } = usePageOwnerQuery(page?.id);

  if (!page) return null;

  const wordCount: number =
    pageEditor?.storage?.characterCount?.words?.() ?? 0;
  const characterCount: number =
    pageEditor?.storage?.characterCount?.characters?.() ?? 0;

  const verificationState = verificationInfo?.verification?.state;
  const isVerified =
    verificationState === "verified" ||
    verificationState === "approved" ||
    verificationState === "expiring";
  const verifiedBy = isVerified
    ? verificationInfo?.verification?.verifiedBy
    : null;
  const verifiedAt = isVerified
    ? verificationInfo?.verification?.verifiedAt
    : null;

  return (
    <>
      <Stack gap="md">
        <PeopleSection
          pageId={page.id}
          slugId={slugId}
          canEdit={page.permissions?.canEdit ?? false}
          creator={page.creator}
          lastUpdatedBy={page.lastUpdatedBy}
          verifiedBy={
            verifiedBy
              ? {
                  id: verifiedBy.id,
                  name: verifiedBy.name ?? "",
                  avatarUrl: verifiedBy.avatarUrl ?? "",
                  email: verifiedBy.email,
                }
              : null
          }
          verifiedAt={verifiedAt}
          showVerifiedBy={verificationEnabled}
          owner={
            ownerInfo?.owner
              ? {
                  id: ownerInfo.owner.id,
                  name: ownerInfo.owner.name,
                  avatarUrl: ownerInfo.owner.avatarUrl ?? "",
                  email: ownerInfo.owner.email,
                }
              : null
          }
          ownerInherited={!!ownerInfo?.ownerInheritedFrom}
        />

        <Divider />

        <StatsSection
          wordCount={wordCount}
          characterCount={characterCount}
          createdAt={page.createdAt}
          updatedAt={page.updatedAt}
        />

        <Divider />

        <BacklinksSection
          incomingCount={counts?.incoming ?? 0}
          outgoingCount={counts?.outgoing ?? 0}
          isLoading={countsLoading}
          onClick={openBacklinks}
        />

        {aboutId && (
          <>
            <Divider />
            <DecisionsSection
              count={decisions?.length ?? 0}
              isLoading={decisionsLoading}
              onClick={openDecisions}
            />
          </>
        )}

        <LabelsSection
          pageId={page.id}
          canEdit={page.permissions?.canEdit ?? false}
          spaceId={space?.archivedAt ? space.id : undefined}
        />
      </Stack>

      <BacklinksModal
        pageId={page.id}
        opened={backlinksOpened}
        onClose={closeBacklinks}
      />
      {aboutId && (
        <DecisionsModal
          aboutId={aboutId}
          opened={decisionsOpened}
          onClose={closeDecisions}
        />
      )}
    </>
  );
}

type Person = {
  id: string;
  name: string;
  avatarUrl: string;
  email?: string | null;
} | null;

function PeopleSection({
  pageId,
  slugId,
  canEdit,
  creator,
  lastUpdatedBy,
  verifiedBy,
  verifiedAt,
  showVerifiedBy,
  owner,
  ownerInherited,
}: {
  pageId: string;
  slugId?: string;
  canEdit: boolean;
  creator: Person;
  lastUpdatedBy: Person;
  verifiedBy: Person;
  verifiedAt?: string | null;
  showVerifiedBy?: boolean;
  owner: Person;
  ownerInherited: boolean;
}) {
  const { t } = useTranslation();
  const verifiedTip =
    verifiedAt && verifiedBy
      ? t("Verified on {{date}}", {
          date: formattedDate(new Date(verifiedAt)),
        })
      : undefined;
  return (
    <Stack gap="xs">
      <PersonRow label={t("Created by")} person={creator} />
      <PersonRow label={t("Last updated by")} person={lastUpdatedBy} />
      {showVerifiedBy && (
        <PersonRow
          label={t("Verified by")}
          person={verifiedBy}
          tip={verifiedTip}
        />
      )}
      <OwnerRow
        pageId={pageId}
        slugId={slugId}
        canEdit={canEdit}
        owner={owner}
        inherited={ownerInherited}
      />
    </Stack>
  );
}

function OwnerRow({
  pageId,
  slugId,
  canEdit,
  owner,
  inherited,
}: {
  pageId: string;
  slugId?: string;
  canEdit: boolean;
  owner: Person;
  inherited: boolean;
}) {
  const { t } = useTranslation();
  const queryClient = useQueryClient();
  const [editing, setEditing] = useState(false);
  const [search, setSearch] = useState("");
  const [debouncedSearch] = useDebouncedValue(search, 200);
  const [saving, setSaving] = useState(false);
  const { data: candidates = [], isLoading } = useOwnerCandidatesQuery(
    pageId,
    debouncedSearch,
    editing && canEdit,
  );

  const saveOwner = async (userId: string | null) => {
    setSaving(true);
    try {
      await setPageProperties(pageId, { owner: userId ?? "" }, true);
      await queryClient.invalidateQueries({ queryKey: [PAGE_OWNER_KEY, pageId] });
      if (slugId) {
        await queryClient.invalidateQueries({ queryKey: ["pages", slugId] });
      }
      setEditing(false);
    } finally {
      setSaving(false);
    }
  };

  if (canEdit && editing) {
    return (
      <Stack gap={4}>
        <Text size="sm" c="dimmed">
          {t("Owner")}
        </Text>
        <Select
          size="xs"
          searchable
          clearable
          placeholder={t("Select account")}
          data={candidates.map((c) => ({
            value: c.id,
            label: c.name || c.email || c.id,
          }))}
          value={owner?.id ?? null}
          searchValue={search}
          onSearchChange={setSearch}
          onChange={(value) => void saveOwner(value)}
          onDropdownClose={() => {
            if (!saving) setEditing(false);
          }}
          nothingFoundMessage={
            isLoading ? t("Loading…") : t("No accounts found")
          }
          disabled={saving}
          comboboxProps={{ withinPortal: true }}
          autoFocus
        />
      </Stack>
    );
  }

  const content = owner ? (
    <Group gap={6} wrap="nowrap">
      <CustomAvatar
        avatarUrl={owner.avatarUrl}
        name={owner.name}
        size={20}
        radius="xl"
      />
      <Text size="sm" lineClamp={1}>
        {owner.name}
      </Text>
      {inherited && (
        <Text size="xs" c="dimmed">
          {t("Inherited")}
        </Text>
      )}
      {isAgentEmail(owner.email) && <AgentBadge />}
    </Group>
  ) : (
    <Text size="sm" c="dimmed">
      —
    </Text>
  );

  return (
    <Group justify="space-between" wrap="nowrap">
      <Text size="sm" c="dimmed">
        {t("Owner")}
      </Text>
      {canEdit ? (
        <UnstyledButton onClick={() => setEditing(true)} style={{ minWidth: 0 }}>
          {content}
        </UnstyledButton>
      ) : (
        content
      )}
    </Group>
  );
}

function PersonRow({
  label,
  person,
  tip,
}: {
  label: string;
  person: Person;
  tip?: string;
}) {
  const content = person ? (
    <Group gap={6} wrap="nowrap">
      <CustomAvatar
        avatarUrl={person.avatarUrl}
        name={person.name}
        size={20}
        radius="xl"
      />
      <Text size="sm" lineClamp={1}>
        {person.name}
      </Text>
      {isAgentEmail(person.email) && <AgentBadge />}
    </Group>
  ) : (
    <Text size="sm" c="dimmed">
      —
    </Text>
  );

  return (
    <Group justify="space-between" wrap="nowrap">
      <Text size="sm" c="dimmed">
        {label}
      </Text>
      {tip ? (
        <Tooltip label={tip} withArrow openDelay={250}>
          <span>{content}</span>
        </Tooltip>
      ) : (
        content
      )}
    </Group>
  );
}

function StatsSection({
  wordCount,
  characterCount,
  createdAt,
  updatedAt,
}: {
  wordCount: number;
  characterCount: number;
  createdAt: Date | string;
  updatedAt: Date | string;
}) {
  const { t } = useTranslation();
  const lastUpdated = useTimeAgo(updatedAt);
  return (
    <Stack gap="xs">
      <Text size="xs" fw={500} c="dimmed">
        {t("Stats")}
      </Text>
      <StatRow label={t("Word count")} value={String(wordCount)} />
      <StatRow label={t("Characters")} value={String(characterCount)} />
      <StatRow
        label={t("Created")}
        value={formattedDate(new Date(createdAt))}
      />
      <StatRow label={t("Last updated")} value={lastUpdated} />
    </Stack>
  );
}

function StatRow({ label, value }: { label: string; value: string }) {
  return (
    <Group justify="space-between" wrap="nowrap">
      <Text size="sm" c="dimmed">
        {label}
      </Text>
      <Text size="sm">{value}</Text>
    </Group>
  );
}

function BacklinksSection({
  incomingCount,
  outgoingCount,
  isLoading,
  onClick,
}: {
  incomingCount: number;
  outgoingCount: number;
  isLoading: boolean;
  onClick: () => void;
}) {
  const { t } = useTranslation();
  return (
    <Stack gap="xs">
      <Text size="xs" fw={500} c="dimmed">
        {t("Backlinks")}
      </Text>
      <BacklinksRow
        label={t("Incoming links")}
        count={incomingCount}
        isLoading={isLoading}
        onClick={onClick}
      />
      <BacklinksRow
        label={t("Outgoing links")}
        count={outgoingCount}
        isLoading={isLoading}
        onClick={onClick}
      />
    </Stack>
  );
}

function DecisionsSection({
  count,
  isLoading,
  onClick,
}: {
  count: number;
  isLoading: boolean;
  onClick: () => void;
}) {
  const { t } = useTranslation();
  return (
    <Stack gap="xs">
      <Text size="xs" fw={500} c="dimmed">
        {t("Decisions")}
      </Text>
      <BacklinksRow
        label={t("About this page")}
        count={count}
        isLoading={isLoading}
        onClick={onClick}
      />
    </Stack>
  );
}

function BacklinksRow({
  label,
  count,
  isLoading,
  onClick,
}: {
  label: string;
  count: number;
  isLoading: boolean;
  onClick: () => void;
}) {
  return (
    <UnstyledButton
      onClick={onClick}
      style={{
        padding: "4px 4px",
        borderRadius: 4,
      }}
    >
      <Group justify="space-between" wrap="nowrap">
        <Text size="sm" c="dimmed">
          {label}
        </Text>
        <Group gap={6} wrap="nowrap">
          {isLoading ? (
            <Skeleton height={18} width={20} />
          ) : (
            <Text size="sm">{count}</Text>
          )}
          <IconChevronRight
            size={16}
            stroke={2}
            color="var(--mantine-color-dimmed)"
          />
        </Group>
      </Group>
    </UnstyledButton>
  );
}
