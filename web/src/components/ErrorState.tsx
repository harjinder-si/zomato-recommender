interface ErrorStateProps {
  message: string;
}

export function ErrorState({ message }: ErrorStateProps) {
  return (
    <div className="state error">
      <div className="error-body">
        <span
          className="material-symbols-outlined error-icon"
          aria-hidden="true"
        >
          warning
        </span>
        <div>
          <h3>Something went wrong</h3>
          <p>{message}</p>
        </div>
      </div>
    </div>
  );
}
