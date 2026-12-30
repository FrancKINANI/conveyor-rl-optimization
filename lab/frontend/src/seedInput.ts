/** Analyse d'un champ de saisie de graines : `11, 22, 33` ou `101-200`. */

export function parseSeedList(text: string): number[] {
  const seeds: number[] = [];
  for (const part of text.split(/[,;\s]+/)) {
    const token = part.trim();
    if (!token) continue;
    const rangeMatch = /^(\d+)\s*-\s*(\d+)$/.exec(token);
    if (rangeMatch) {
      const start = Number(rangeMatch[1]);
      const end = Number(rangeMatch[2]);
      if (start <= end) {
        for (let seed = start; seed <= end; seed += 1) {
          seeds.push(seed);
        }
      }
      continue;
    }
    const value = Number(token);
    if (Number.isInteger(value)) {
      seeds.push(value);
    }
  }
  return Array.from(new Set(seeds));
}

export function formatSeedList(seeds: number[]): string {
  return seeds.join(", ");
}
