import assert from "node:assert/strict";
import { test } from "node:test";
import { eventCalendar } from "../frontend/js/calendar.js";

test("calendar export writes UTC dates, escapes content and folds UTF-8 without splitting characters", () => {
  const description = "🪶 café, chá; livros\\novos\n".repeat(10);
  const calendar = eventCalendar({
    id: 42,
    starts_at: "2028-08-01T20:00:00-03:00",
    duration_minutes: 90,
    title: "Clube: contos, crônicas",
    description,
    location: "Sala 1; piso 2",
    book_title: "Contos",
  }, "bookclub.example", new Date("2028-07-01T01:00:00Z"));

  for (const line of calendar.split("\r\n")) assert.ok(Buffer.byteLength(line) <= 75);
  const unfolded = calendar.replace(/\r\n /g, "");
  assert.match(unfolded, /UID:bookclub-event-42@bookclub\.example\r\n/);
  assert.match(unfolded, /DTSTAMP:20280701T010000Z\r\n/);
  assert.match(unfolded, /DTSTART:20280801T230000Z\r\n/);
  assert.match(unfolded, /DTEND:20280802T003000Z\r\n/);
  assert.ok(unfolded.includes("SUMMARY:Clube: contos\\, crônicas\r\n"));
  assert.ok(unfolded.includes("DESCRIPTION:Contos\\n🪶 café\\, chá\\; livros\\\\novos\\n"));
  assert.ok(unfolded.includes("LOCATION:Sala 1\\; piso 2\r\n"));
});
