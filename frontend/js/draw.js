// Suggestions remain local until the organizer confirms a book through the API.
export function drawBook(candidates, seenIds, previousId = null) {
  if (!candidates.length) return null;
  let available = candidates.filter((book) => !seenIds.has(book.id));
  if (!available.length) {
    seenIds.clear();
    available = candidates.filter((book) => book.id !== previousId);
    if (!available.length) available = candidates;
  }
  const random = new Uint32Array(1);
  crypto.getRandomValues(random);
  const book = available[Math.floor((random[0] / 2 ** 32) * available.length)];
  seenIds.add(book.id);
  return book;
}
