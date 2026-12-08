// The talk and what follows it, by slide id.
//
// Since December 7, 2026 the deck has at most 120 slides. The talk is every slide up to "Questions". The part with the
// key "x" follows it: the consolidated details and proofs for questions (d12_backup.js) and the list of references.
// The deck of 199 slides kept 84 slides out of a route of 115; those 84 are now the backup slides, and what repeated
// was removed. presentation/README.md lists where each of the earlier slides went.
//
// SKIP shortens the talk further without removing a slide from the deck: an id listed here stays in the file and is
// left out of the timing. Slides are named by id and not by number, so adding or moving a slide does not change the
// list. build.js and words.js stop with an error when an id below is not in the deck.
const WPM = 130;                               // spoken words a minute, the pace the notes are written for

const SKIP = [];

const out = (id) => id[0] === "x" || SKIP.includes(id);   // not part of the talk

// Slides, spoken words and minutes of the whole deck and of the talk. order: slide ids in deck order; by: words by id.
function summarize(order, by) {
  const unknown = SKIP.filter((id) => !order.includes(id));
  if (unknown.length) throw new Error("route.js names slides that are not in the deck: " + unknown.join(", "));
  const count = (ids) => ({ slides: ids.length, words: ids.reduce((a, id) => a + (by[id] || 0), 0) });
  const whole = count(order), route = count(order.filter((id) => !out(id)));
  for (const x of [whole, route]) x.minutes = x.words / WPM;
  return { whole, route, skipped: order.filter(out) };
}
// One line for the notes of the Outline slide.
function timingLine(order, by) {
  const { whole, route } = summarize(order, by);
  return "Timing: the talk is the first " + route.slides + " of the " + whole.slides + " slides, and its notes take about " + Math.round(route.minutes) + " minutes at " + WPM +
    " words a minute. The " + (whole.slides - route.slides) + " slides after the Questions slide are backup for questions and the list of references; the name Backup in the footer opens them.";
}
module.exports = { WPM, SKIP, out, summarize, timingLine };
