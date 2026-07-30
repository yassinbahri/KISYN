export function formatTimestamp(value: string): string {
  return new Date(value).toLocaleString();
}

export function formatTagLabel(tag: string): string {
  return tag.replace(/_/g, " ");
}
