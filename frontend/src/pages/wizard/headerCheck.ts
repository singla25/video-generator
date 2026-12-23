/** "R-012" and "R-450" have the same shape: letters become a, digits 9, runs are kept short. */
function shape(cell: string): string {
  return cell
    .trim()
    .replace(/\p{L}+/gu, 'a')
    .replace(/\d+/g, '9');
}

/**
 * True when the title row looks like one more data row: a cell with a digit has the same shape as
 * every sample cell below it (an ID column without a title). The server always reads the first row
 * as titles, so that person would silently get no video.
 */
export function looksLikeData(headers: string[], rows: string[][]): boolean {
  if (rows.length === 0) return false;
  return headers.some((header, column) => {
    if (!/\d/.test(header)) return false;
    const wanted = shape(header);
    return rows.every((cells) => shape(cells[column] ?? '') === wanted);
  });
}
