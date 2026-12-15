type Props = {
  statements: string[];
};

export function Limitations({ statements }: Props) {
  return (
    <section className="limitations">
      <h2>About this window</h2>
      <ul>
        {statements.map((statement) => (
          <li key={statement}>{statement}</li>
        ))}
      </ul>
    </section>
  );
}
