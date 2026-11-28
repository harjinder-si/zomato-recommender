import type { RankedRecommendation, RecommendationMode } from "../api/types";
import { budgetLabel, formatCost, formatRating } from "../utils/format";

interface RestaurantCardProps {
  item: RankedRecommendation;
  mode: Extract<RecommendationMode, "ai" | "fallback">;
}

export function RestaurantCard({ item, mode }: RestaurantCardProps) {
  const ratingValue =
    item.rating === null || item.rating === undefined
      ? null
      : Number(item.rating);
  const ratingHigh = ratingValue !== null && ratingValue >= 4;
  const band = budgetLabel(item.budget_band);
  const isAi = mode === "ai";

  return (
    <article className={`card${isAi ? " ai-glow" : ""}`}>
      <div className="card-top">
        <div className="card-identity">
          <span className={`rank${isAi ? "" : " muted"}`}>#{item.rank}</span>
          <div>
            <h3>{item.name}</h3>
            <p className="card-meta">
              {item.location ? (
                <>
                  <span className="loc">
                    <span
                      className="material-symbols-outlined"
                      aria-hidden="true"
                    >
                      location_on
                    </span>
                    {item.location}
                  </span>
                  <span>·</span>
                </>
              ) : null}
              <span className="cost">{formatCost(item.cost_for_two)}</span>
            </p>
          </div>
        </div>
        <div className={`rating-pill${ratingHigh ? " high" : ""}`}>
          <span className="material-symbols-outlined" aria-hidden="true">
            star
          </span>
          <span>{formatRating(item.rating)}</span>
        </div>
      </div>

      <div className="tags">
        {item.cuisines.slice(0, 4).map((cuisine) => (
          <span key={cuisine} className="tag">
            {cuisine}
          </span>
        ))}
        {band ? <span className="tag band">{band} budget</span> : null}
      </div>

      {item.explanation ? (
        <div className={`why${isAi ? "" : " fallback"}`}>
          <div className="why-head">
            <span className="material-symbols-outlined" aria-hidden="true">
              {isAi ? "psychology" : "info"}
            </span>
            <div>
              <span className="why-label">
                {isAi ? "Semantic match justification" : "Note"}
              </span>
              <p>{item.explanation}</p>
            </div>
          </div>
        </div>
      ) : null}
    </article>
  );
}
