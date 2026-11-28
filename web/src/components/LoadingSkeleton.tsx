export function LoadingSkeleton() {
  return (
    <div className="state loading">
      <div className="skeleton-block">
        <div className="skeleton-row">
          <div className="skeleton line w-64" />
          <div className="skeleton pill" />
        </div>
        <div className="skeleton banner" />
        <div className="skeleton card-skel" />
        <div className="skeleton card-skel" />
      </div>
      <p className="loading-copy">
        Ranking restaurants… this can take a few seconds.
      </p>
    </div>
  );
}
