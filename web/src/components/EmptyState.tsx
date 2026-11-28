interface EmptyStateProps {
  message: string;
}

export function EmptyState({ message }: EmptyStateProps) {
  return (
    <div className="state empty">
      <div className="empty-icon" aria-hidden="true">
        <span className="material-symbols-outlined">search_off</span>
      </div>
      <h3>No restaurants match all criteria</h3>
      <p>{message}</p>
      <ul className="tip-list">
        <li>Try another location</li>
        <li>Clear or broaden cuisine</li>
        <li>Lower the minimum rating</li>
        <li>Switch budget band</li>
      </ul>
    </div>
  );
}
