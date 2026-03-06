import { Header } from "@/components/Header";
import { ServicesSection } from "@/components/ServicesSection";
import { SoilCard } from "@/components/SoilCard";
import { soilTypes } from "@/lib/soil-types";

export default function Index() {
  return (
    <div className="app-container">
      <Header />
      <main className="main-content">
        <ServicesSection />
        <div className="grid">
          {soilTypes.map((soil) => (
            <SoilCard key={soil.id} soil={soil} />
          ))}
        </div>
      </main>
    </div>
  );
}
