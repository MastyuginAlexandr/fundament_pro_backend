import { Header } from "@/components/Header";
import "../styles/calculation.css";

export default function Calculation() {
  return (
    <div className="app-container">
      <Header />
      <div className="calculation-container">
        <div className="calculation-card">
          <h1 className="calculation-title">Состав заявки</h1>

          {/* Info Boxes */}
          <div className="info-boxes">
            <div className="info-box">
              <div className="info-box-label">Номер заявки</div>
              <div className="info-box-value">#2024-001</div>
            </div>
            <div className="info-box">
              <div className="info-box-label">Дата создания</div>
              <div className="info-box-value">15.03.2024</div>
            </div>
            <div className="info-box">
              <div className="info-box-label">Требуемая нагрузка</div>
              <input type="text" className="info-box-input" />
            </div>
          </div>

          {/* Items List */}
          <div className="items-list">
            {/* First Item */}
            <div className="item">
              <div className="item-image">
                <img
                  src="https://api.builder.io/api/v1/image/assets/TEMP/ac609a5190195e4b585fe1ba8b54fd1bdf863037?width=342"
                  alt="Глина мягкопластичная"
                />
              </div>
              <div className="item-content">
                <h3 className="item-title">Глина мягкопластичная</h3>
                <div className="item-details">
                  Расчётное сопротивление грунта:
                </div>
                <div className="item-resistance">150 кПа</div>
              </div>
              <div className="item-depth">
                <div className="item-depth-label">Глубина вхождения сваи</div>
                <input type="text" className="item-depth-input" />
              </div>
            </div>

            {/* Second Item */}
            <div className="item">
              <div className="item-image">
                <img
                  src="https://api.builder.io/api/v1/image/assets/TEMP/ac609a5190195e4b585fe1ba8b54fd1bdf863037?width=342"
                  alt="Глина мягкопластичная"
                />
              </div>
              <div className="item-content">
                <h3 className="item-title">Глина мягкопластичная</h3>
                <div className="item-details">
                  Расчётное сопротивление грунта:
                </div>
                <div className="item-resistance">150 кПа</div>
              </div>
              <div className="item-depth">
                <div className="item-depth-label">Глубина вхождения сваи</div>
                <input type="text" className="item-depth-input" />
              </div>
            </div>
          </div>

          {/* Results Section */}
          <div className="results-section">
            <div className="results-label">Результат расчёта</div>
            <div className="results-values">
              <div className="result-item">
                <div className="result-value">120м</div>
                <div className="result-label">Суммарная глубина</div>
              </div>
              <div className="result-item">
                <div className="result-value">24шт</div>
                <div className="result-label">Количество свай</div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
