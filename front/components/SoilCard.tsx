import { SoilType } from "@/lib/soil-types";

interface SoilCardProps {
  soil: SoilType;
}

export function SoilCard({ soil }: SoilCardProps) {
  return (
    <div className="soil-card">
      <div className="soil-card-image">
        <img src={soil.image} alt={soil.name} />
      </div>
      <div className="soil-card-content">
        <h3 className="soil-card-title">{soil.name}</h3>
        <p className="soil-card-resistance">{soil.resistance}</p>
      </div>
    </div>
  );
}
