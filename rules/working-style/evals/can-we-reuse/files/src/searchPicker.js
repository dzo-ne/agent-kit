// Type-to-search box: filters options by every typed word.
export function createSearchPicker({ options, onpick }) {
  let query = "";
  const matches = () => {
    const words = query.toLowerCase().split(/\s+/).filter(Boolean);
    return options().filter((o) => words.every((w) => o.label.toLowerCase().includes(w)));
  };
  return {
    type(text) { query = text; return matches(); },
    enter() { const m = matches(); if (m.length === 1) onpick(m[0].value); },
    html: () =>
      `<input type="search" value="${query}"><ul>${matches().map((o) => `<li>${o.label}</li>`).join("")}</ul>`,
  };
}
