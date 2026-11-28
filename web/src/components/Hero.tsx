export function Hero() {
  return (
    <section className="hero" aria-labelledby="hero-title">
      <div className="eyebrow">
        <span className="eyebrow-dot" aria-hidden="true" />
        Dataset-backed gastronomy intelligence
      </div>
      <h1 id="hero-title">Find your next table, curated & ranked by AI</h1>
      <p className="lede">
        Hard filters prune real venues first; the model ranks only verified
        matches and explains why each one fits.
      </p>
    </section>
  );
}
