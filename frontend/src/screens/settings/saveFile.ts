/** Lets the browser save a file that is already loaded. */
export function saveFile(file: Blob, name: string) {
  const link = document.createElement('a')
  link.href = URL.createObjectURL(file)
  link.download = name
  link.click()
  // Later, because some browsers only start to read the file after the click.
  setTimeout(() => URL.revokeObjectURL(link.href), 60_000)
}
