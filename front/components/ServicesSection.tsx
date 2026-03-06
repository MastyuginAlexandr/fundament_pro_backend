import { ShoppingCart } from "lucide-react";
import { useState } from "react";

export function ServicesSection() {
  const [searchQuery, setSearchQuery] = useState("");

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault();
    console.log("Search:", searchQuery);
  };

  return (
    <section className="services-section">
      <h2 className="services-title">
        Услуги по расчёту свайных фундаментов для типов грунта
      </h2>

      <form onSubmit={handleSearch} className="search-container">
        <div className="search-wrapper">
          <input
            type="text"
            placeholder="Поиск по типу грунта..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="search-input"
          />
        </div>
        <button type="submit" className="search-button">
          Поиск
        </button>
        <button
          type="button"
          className="cart-button"
          title="Shopping Cart"
        >
          <ShoppingCart className="cart-icon" />
          <span className="cart-badge">2</span>
        </button>
      </form>
    </section>
  );
}
