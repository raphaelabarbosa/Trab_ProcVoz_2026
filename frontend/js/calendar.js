function escapeCalendarText(value) {
  return String(value).replace(/\\/g, "\\\\").replace(/\r\n|\r|\n/g, "\\n")
    .replace(/,/g, "\\,").replace(/;/g, "\\;");
}

function calendarTimestamp(date) {
  return date.toISOString().replace(/[-:]/g, "").replace(/\.\d{3}Z$/, "Z");
}

function foldLine(line) {
  const bytes = new TextEncoder();
  let size = 0;
  let folded = "";
  for (const character of line) {
    const width = bytes.encode(character).length;
    if (size + width > 75) {
      folded += "\r\n ";
      size = 1;
    }
    folded += character;
    size += width;
  }
  return folded;
}

export function eventCalendar(event, calendarHost, now = new Date()) {
  const start = new Date(event.starts_at_utc || event.starts_at);
  const end = new Date(start.getTime() + event.duration_minutes * 60000);
  const description = [event.book_title, event.description].filter(Boolean).join("\n");
  return [
    "BEGIN:VCALENDAR",
    "VERSION:2.0",
    "PRODID:-//BookClub//Agenda//PT-BR",
    "BEGIN:VEVENT",
    `UID:bookclub-event-${event.id}@${calendarHost}`,
    `DTSTAMP:${calendarTimestamp(now)}`,
    `DTSTART:${calendarTimestamp(start)}`,
    `DTEND:${calendarTimestamp(end)}`,
    `SUMMARY:${escapeCalendarText(event.title)}`,
    ...(description ? [`DESCRIPTION:${escapeCalendarText(description)}`] : []),
    ...(event.location ? [`LOCATION:${escapeCalendarText(event.location)}`] : []),
    "END:VEVENT",
    "END:VCALENDAR",
    "",
  ].map(foldLine).join("\r\n");
}
export function eventLocalValue(event) {
  if (!event.starts_at_utc) return event.starts_at;
  const date = new Date(event.starts_at_utc);
  return new Date(date.getTime() - date.getTimezoneOffset() * 60000).toISOString().slice(0, 16);
}
