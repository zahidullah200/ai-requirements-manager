/** Save a Blob, or a data: address, as a file. */
export function downloadFile(content, name) {
  const url = content instanceof Blob ? URL.createObjectURL(content) : content;
  const link = document.createElement("a");
  link.href = url;
  link.download = name;
  link.click();
  if (content instanceof Blob) URL.revokeObjectURL(url);
}
