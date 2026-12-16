type Props = {
  statements: string[];
  citation: string;
};

export function Limitations({ statements, citation }: Props) {
  return (
    <section className="sources">
      <h2>Data and limits</h2>
      <ul>
        {statements.map((statement) => (
          <li key={statement}>{statement}</li>
        ))}
      </ul>
      <p>Map tiles and facility locations © OpenStreetMap contributors, ODbL.</p>
      <p>{citation}</p>
      <p>Copernicus organisations are not liable for this use and do not endorse the project.</p>
    </section>
  );
}
