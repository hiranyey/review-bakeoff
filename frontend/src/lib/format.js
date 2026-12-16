export function formatWhen(value) {
  if (!value) return "";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  return date.toLocaleDateString(undefined, {
    month: "short",
    day: "numeric",
    year: "numeric",
  });
}

export function parseTags(raw) {
  return raw
    .split(",")
    .map((part) => part.trim())
    .filter(Boolean);
}

export const STATUS_LABELS = {
  unread: "Unread",
  reading: "Reading",
  read: "Read",
};
