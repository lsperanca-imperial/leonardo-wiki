import { useCallback, useEffect, useState } from "react";
import { useStore } from "jotai";
import { useQueryClient } from "@tanstack/react-query";
import {
  ActionIcon,
  Anchor,
  Badge,
  Button,
  Group,
  MultiSelect,
  Select,
  Stack,
  Text,
  TextInput,
  Switch,
} from "@mantine/core";
import { useDebouncedValue } from "@mantine/hooks";
import { IconPlus, IconTrash } from "@tabler/icons-react";
import { useTranslation } from "react-i18next";
import {
  getPageProperties,
  setPageProperties,
  type PropertyDefinition,
} from "@/leonardo/properties/property-service";
import { RefChip } from "@/leonardo/properties/ref-chip";
import { kindOfClient } from "@/leonardo/properties/kind-of";
import { applyConfirmedTreeMove } from "@/features/page/tree/hooks/apply-confirmed-tree-move";
import { useQueryEmit } from "@/features/websocket/use-query-emit";
import {
  PAGE_OWNER_KEY,
  useOwnerCandidatesQuery,
  usePageOwnerQuery,
} from "@/features/page-details/queries/owner-query";

type Props = {
  pageId: string;
  editable: boolean;
  onFilterByProperty?: (key: string, value: unknown) => void;
};

export function PropertyPanel({ pageId, editable, onFilterByProperty }: Props) {
  const { t } = useTranslation();
  const store = useStore();
  const emit = useQueryEmit();
  const queryClient = useQueryClient();
  const [definitions, setDefinitions] = useState<PropertyDefinition[]>([]);
  const [values, setValues] = useState<Record<string, unknown>>({});
  const [open, setOpen] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    try {
      const data = await getPageProperties(pageId);
      setDefinitions(data.definitions);
      setValues(data.properties ?? {});
      setError(null);
    } catch (err: any) {
      setError(
        err?.response?.data?.message ?? err?.message ?? "Failed to load properties",
      );
    }
  }, [pageId]);

  useEffect(() => {
    void load();
  }, [load]);

  const saveKey = async (key: string, value: unknown) => {
    if (!editable) return;
    if (key === "kind") return;
    setSaving(true);
    try {
      const data = await setPageProperties(pageId, { [key]: value }, true);
      setValues(data.properties ?? {});
      setError(null);
      if (key === "owner") {
        await queryClient.invalidateQueries({
          queryKey: [PAGE_OWNER_KEY, pageId],
        });
      }
      if (data.treeMove) {
        applyConfirmedTreeMove(store.get, store.set, emit, data.treeMove);
      }
    } catch (err: any) {
      const body = err?.response?.data;
      setError(
        body?.message ??
          (typeof body === "string" ? body : null) ??
          err?.message ??
          "Failed to save",
      );
    } finally {
      setSaving(false);
    }
  };

  if (!definitions.length && !Object.keys(values).length) {
    return null;
  }

  const derivedKind = kindOfClient(String(values.type ?? ""));

  return (
    <div
      style={{
        margin: "0 0 12px",
        padding: "8px 12px",
        border: "1px solid var(--mantine-color-gray-3)",
        borderRadius: 8,
      }}
    >
      <Group justify="space-between" mb={open ? 8 : 0}>
        <Text size="sm" fw={600}>
          {t("Properties", { defaultValue: "Properties" })}
        </Text>
        <Group gap="xs">
          {(derivedKind === "decision" || derivedKind === "log") && (
            <Badge size="xs" variant="outline">
              {derivedKind === "decision" ? "Decision" : "Log"}
            </Badge>
          )}
          {saving && (
            <Badge size="xs" variant="light">
              saving…
            </Badge>
          )}
          <Button
            size="compact-xs"
            variant="subtle"
            onClick={() => setOpen((v) => !v)}
          >
            {open ? "Hide" : "Show"}
          </Button>
        </Group>
      </Group>
      {error && (
        <Text size="xs" c="red" mb={6}>
          {error}
        </Text>
      )}
      {open && (
        <Stack gap={6}>
          {definitions
            .filter((d) => d.key !== "kind")
            .map((def) => (
              <PropertyRow
                key={def.id}
                def={def}
                value={values[def.key]}
                pageId={pageId}
                editable={editable && def.key !== "title"}
                onChange={(v) => void saveKey(def.key, v)}
                onFilter={
                  onFilterByProperty
                    ? (v) => onFilterByProperty(def.key, v)
                    : undefined
                }
              />
            ))}
        </Stack>
      )}
    </div>
  );
}

function PropertyRow({
  def,
  value,
  pageId,
  editable,
  onChange,
  onFilter,
}: {
  def: PropertyDefinition;
  value: unknown;
  pageId: string;
  editable: boolean;
  onChange: (v: unknown) => void;
  onFilter?: (v: unknown) => void;
}) {
  const options = def.options?.filter(Boolean) ?? [];
  const optionData = options.map((o) => ({ value: o, label: o }));

  if (def.type === "user" || def.key === "owner") {
    return (
      <UserPropertyRow
        label={def.label}
        pageId={pageId}
        value={value == null || value === "" ? null : String(value)}
        editable={editable}
        onChange={onChange}
      />
    );
  }

  if (def.key === "type") {
    const classData = (def.options ?? []).map((o) => ({
      value: o,
      label: o,
    }));
    return (
      <Select
        size="xs"
        label="Class"
        data={classData}
        value={value == null || value === "" ? null : String(value)}
        disabled={!editable}
        searchable
        onChange={(next) => onChange(next ?? "")}
      />
    );
  }

  if (def.type === "bool") {
    return (
      <Group justify="space-between">
        <Text size="sm">{def.label}</Text>
        <Switch
          size="xs"
          checked={!!value}
          disabled={!editable}
          onChange={(e) => onChange(e.currentTarget.checked)}
        />
      </Group>
    );
  }

  if (def.type === "ref") {
    return (
      <Stack gap={4}>
        <Text size="sm">{def.label}</Text>
        {editable ? (
          <TextInput
            size="xs"
            placeholder="prefix:stem"
            defaultValue={value == null ? "" : String(value)}
            key={`${def.key}-${String(value ?? "")}`}
            onBlur={(e) => {
              const next = e.currentTarget.value;
              if (String(value ?? "") !== next) onChange(next);
            }}
          />
        ) : (
          <RefChip value={String(value ?? "")} />
        )}
      </Stack>
    );
  }

  if (def.type === "ref[]" || def.type === "url[]" || def.type === "text[]" || def.type === "page[]") {
    if (def.type === "text[]" && options.length > 0) {
      const list = Array.isArray(value) ? value.map(String) : [];
      return (
        <MultiSelect
          size="xs"
          label={def.label}
          data={optionData}
          value={list}
          disabled={!editable}
          onChange={(next) => onChange(next)}
          searchable
        />
      );
    }
    const list = Array.isArray(value) ? value.map(String) : [];
    return (
      <Stack gap={4}>
        <Text size="sm">{def.label}</Text>
        {list.map((item, idx) => (
          <Group key={`${def.key}-${idx}`} gap={4}>
            {def.type === "url[]" && item.startsWith("http") ? (
              <Anchor href={item} size="xs" target="_blank" style={{ flex: 1 }}>
                {item}
              </Anchor>
            ) : def.type === "ref[]" && !editable ? (
              <RefChip value={item} />
            ) : (
              <TextInput
                size="xs"
                style={{ flex: 1 }}
                defaultValue={item}
                key={`${def.key}-${idx}-${item}`}
                disabled={!editable}
                onBlur={(e) => {
                  const next = [...list];
                  next[idx] = e.currentTarget.value;
                  onChange(next);
                }}
              />
            )}
            {editable && (
              <ActionIcon
                size="sm"
                variant="subtle"
                color="red"
                onClick={() => onChange(list.filter((_, i) => i !== idx))}
              >
                <IconTrash size={14} />
              </ActionIcon>
            )}
          </Group>
        ))}
        {editable && (
          <Button
            size="compact-xs"
            variant="light"
            leftSection={<IconPlus size={12} />}
            onClick={() => onChange([...list, ""])}
          >
            Add
          </Button>
        )}
      </Stack>
    );
  }

  if (def.type === "text" && options.length > 0) {
    return (
      <Select
        size="xs"
        label={def.label}
        data={optionData}
        value={value == null || value === "" ? null : String(value)}
        disabled={!editable}
        clearable
        onChange={(next) => onChange(next ?? "")}
        onClick={() => value != null && value !== "" && onFilter?.(value)}
      />
    );
  }

  return (
    <TextInput
      size="xs"
      label={def.label}
      description={
        def.type === "date"
          ? "YYYY-MM-DD"
          : def.type === "url"
            ? "https://…"
            : def.type === "id"
              ? "prefix:stem"
              : undefined
      }
      defaultValue={value == null ? "" : String(value)}
      key={`${def.key}-${String(value ?? "")}`}
      disabled={!editable}
      onBlur={(e) => {
        const next = e.currentTarget.value;
        if (String(value ?? "") !== next) onChange(next);
      }}
      onDoubleClick={() => value != null && value !== "" && onFilter?.(value)}
    />
  );
}

function UserPropertyRow({
  label,
  pageId,
  value,
  editable,
  onChange,
}: {
  label: string;
  pageId: string;
  value: string | null;
  editable: boolean;
  onChange: (v: unknown) => void;
}) {
  const { t } = useTranslation();
  const [search, setSearch] = useState("");
  const [debouncedSearch] = useDebouncedValue(search, 200);
  const { data: ownerInfo } = usePageOwnerQuery(pageId);
  const { data: candidates = [], isLoading } = useOwnerCandidatesQuery(
    pageId,
    debouncedSearch,
    editable,
  );

  const selectedLabel =
    ownerInfo?.ownerId === value
      ? ownerInfo?.owner?.name || ownerInfo?.owner?.email || value
      : value;

  const data = [
    ...candidates.map((c) => ({
      value: c.id,
      label: c.name || c.email || c.id,
    })),
  ];
  if (value && !data.some((d) => d.value === value)) {
    data.unshift({ value, label: selectedLabel || value });
  }

  if (!editable) {
    return (
      <Group justify="space-between">
        <Text size="sm">{label}</Text>
        <Text size="sm" c={value ? undefined : "dimmed"}>
          {selectedLabel || "—"}
        </Text>
      </Group>
    );
  }

  return (
    <Select
      size="xs"
      label={label}
      searchable
      clearable
      data={data}
      value={value}
      searchValue={search}
      onSearchChange={setSearch}
      onChange={(next) => onChange(next ?? "")}
      nothingFoundMessage={isLoading ? t("Loading…") : t("No accounts found")}
      comboboxProps={{ withinPortal: true }}
    />
  );
}
