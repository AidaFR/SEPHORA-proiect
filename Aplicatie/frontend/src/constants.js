export const SKIN_LABELS = { dry: "uscat", oily: "gras", combination: "mixt", normal: "normal" };
export const SKIN_CARDS = [
  { id: "dry", title: "Ten uscat", text: "Se simte întins, are nevoie de hidratare" },
  { id: "oily", title: "Ten gras", text: "Luciu în zona T, pori vizibili" },
  { id: "combination", title: "Ten mixt", text: "Gras în zona T, normal sau uscat în rest" },
  { id: "normal", title: "Ten normal", text: "Echilibrat, fără probleme majore" },
];
export const money = (v) => `$${Number(v).toFixed(2)}`;

export const CATEGORY_LABELS = {
  "Moisturizers": "Creme hidratante", "Treatments": "Seruri și tratamente", "Cleansers": "Curățare",
  "Value & Gift Sets": "Seturi și cadouri", "Eye Care": "Îngrijire ochi", "Masks": "Măști",
  "Mini Size": "Mărimi mini", "Sunscreen": "Protecție solară", "High Tech Tools": "Dispozitive",
  "Wellness": "Wellness", "Lip Balms & Treatments": "Buze", "Self Tanners": "Autobronzant",
};
export const catLabel = (c) => CATEGORY_LABELS[c] || c;
export const SORTS = [
  ["popular", "Cele mai populare"], ["rating", "Cele mai bine evaluate"],
  ["price_asc", "Preț crescător"], ["price_desc", "Preț descrescător"],
];
