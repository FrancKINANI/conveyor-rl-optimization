interface Series {
  name: string;
  values: number[];
  color: string;
}

interface LineChartProps {
  title: string;
  series: Series[];
  yMin?: number;
  yMax?: number;
}

const WIDTH = 520;
const HEIGHT = 180;
const PADDING = 28;

/** Graphique SVG passif : trace uniquement les séries fournies par l'API. */
export function LineChart({ title, series, yMin, yMax }: LineChartProps) {
  const allValues = series.flatMap((item) => item.values);
  if (allValues.length === 0) {
    return (
      <figure className="chart">
        <figcaption>{title}</figcaption>
        <p className="muted">Aucune donnée.</p>
      </figure>
    );
  }
  const min = yMin ?? Math.min(...allValues);
  const max = yMax ?? Math.max(...allValues);
  const span = max - min || 1;
  const maxLength = Math.max(...series.map((item) => item.values.length), 1);
  const xOf = (index: number) =>
    PADDING + (index / Math.max(maxLength - 1, 1)) * (WIDTH - 2 * PADDING);
  const yOf = (value: number) =>
    HEIGHT - PADDING - ((value - min) / span) * (HEIGHT - 2 * PADDING);

  return (
    <figure className="chart">
      <figcaption>{title}</figcaption>
      <svg viewBox={`0 0 ${WIDTH} ${HEIGHT}`} role="img" aria-label={title}>
        <line
          x1={PADDING}
          y1={HEIGHT - PADDING}
          x2={WIDTH - PADDING}
          y2={HEIGHT - PADDING}
          stroke="#cbd5e1"
        />
        <line
          x1={PADDING}
          y1={PADDING}
          x2={PADDING}
          y2={HEIGHT - PADDING}
          stroke="#cbd5e1"
        />
        <text x={4} y={PADDING + 4} className="chart-tick">
          {max.toFixed(2)}
        </text>
        <text x={4} y={HEIGHT - PADDING + 4} className="chart-tick">
          {min.toFixed(2)}
        </text>
        {series.map((item) => (
          <polyline
            key={item.name}
            fill="none"
            stroke={item.color}
            strokeWidth={2}
            points={item.values
              .map((value, index) => `${xOf(index)},${yOf(value)}`)
              .join(" ")}
          />
        ))}
      </svg>
      <div className="chart-legend">
        {series.map((item) => (
          <span key={item.name}>
            <i style={{ background: item.color }} /> {item.name}
          </span>
        ))}
      </div>
    </figure>
  );
}
