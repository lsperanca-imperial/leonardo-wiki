import {
  Button,
  Center,
  Group,
  Loader,
  Modal,
  Stack,
  Text,
  UnstyledButton,
} from "@mantine/core";
import { Link } from "react-router-dom";
import { useTranslation } from "react-i18next";
import {
  DecisionItem,
  usePageDecisionsQuery,
} from "@/features/page-details/queries/decisions-query";
import { buildPageUrl, getPageTitle } from "@/features/page/page.utils.ts";
import { getPageIcon } from "@/lib";

interface DecisionsModalProps {
  aboutId: string;
  opened: boolean;
  onClose: () => void;
}

export function DecisionsModal({
  aboutId,
  opened,
  onClose,
}: DecisionsModalProps) {
  const { t } = useTranslation();
  const { data, isLoading } = usePageDecisionsQuery(
    opened ? aboutId : undefined,
  );
  const items = data ?? [];

  return (
    <Modal.Root opened={opened} onClose={onClose} size={640} yOffset="10vh">
      <Modal.Overlay />
      <Modal.Content>
        <Modal.Header>
          <Modal.Title fw={500}>{t("Decisions")}</Modal.Title>
          <Modal.CloseButton aria-label={t("Close")} />
        </Modal.Header>
        <Modal.Body>
          <Stack gap="xs">
            <Text size="sm" fw={500} c="dimmed">
              {t("Decisions about this page ({{count}})", {
                count: items.length,
              })}
            </Text>
            <DecisionsList
              items={items}
              isLoading={isLoading}
              onItemClick={onClose}
            />
          </Stack>
        </Modal.Body>
      </Modal.Content>
    </Modal.Root>
  );
}

function DecisionsList({
  items,
  isLoading,
  onItemClick,
}: {
  items: DecisionItem[];
  isLoading: boolean;
  onItemClick: () => void;
}) {
  const { t } = useTranslation();

  if (isLoading) {
    return (
      <Center py="sm">
        <Loader size="sm" />
      </Center>
    );
  }

  if (items.length === 0) {
    return (
      <Text c="dimmed" size="sm" py="md">
        {t("No decisions about this page.")}
      </Text>
    );
  }

  const handleClick = (e: React.MouseEvent) => {
    if (e.metaKey || e.ctrlKey || e.shiftKey || e.button === 1) {
      return;
    }
    onItemClick();
  };

  return (
    <Stack gap={4}>
      {items.map((item) => (
        <UnstyledButton
          key={item.id}
          component={Link}
          to={
            item.space?.slug
              ? buildPageUrl(
                  item.space.slug,
                  item.slugId,
                  item.title ?? undefined,
                )
              : "#"
          }
          onClick={handleClick}
          style={{ padding: "8px 4px", borderRadius: 4, userSelect: "none" }}
        >
          <Group gap="xs" wrap="nowrap">
            {getPageIcon(item.icon ?? "")}
            <Stack gap={0} style={{ flex: 1, minWidth: 0 }}>
              <Text size="sm" fw={500} lineClamp={1}>
                {getPageTitle(item.title, undefined, t)}
              </Text>
              {item.space?.name && (
                <Text size="xs" c="dimmed" lineClamp={1}>
                  {item.space.name}
                </Text>
              )}
            </Stack>
          </Group>
        </UnstyledButton>
      ))}
      {items.length >= 50 && (
        <Button variant="subtle" size="xs" disabled mt="xs">
          {t("Showing first 50")}
        </Button>
      )}
    </Stack>
  );
}
