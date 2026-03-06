import { Header } from "@/components/Header";
import "../styles/details.css";

export default function Details() {
  return (
    <div className="app-container">
      <Header />
      <div className="details-container">
        <div className="details-card">
          <div className="details-content">
            {/* Left side - Image */}
            <div className="details-image">
              <img
                src="https://api.builder.io/api/v1/image/assets/TEMP/69381aa29d912ccd0b47090d969462e2c61dd632?width=752"
                alt="Глина мягкопластичная"
              />
            </div>

            {/* Right side - Information */}
            <div className="details-right">
              {/* Title */}
              <h1 className="details-title">Глина мягкопластичная</h1>

              {/* Technical Parameters */}
              <div className="parameters-section">
                <h2 className="section-title">Технические параметры</h2>

                <div className="parameter-item">
                  <div className="parameter-label">
                    Расчётное сопротивление грунта:
                  </div>
                  <div className="parameter-value">150 кПа</div>
                </div>

                <div className="parameter-item">
                  <div className="parameter-label">Категория плотности:</div>
                  <div className="parameter-value">Мягкопластичная</div>
                </div>
              </div>

              {/* Description */}
              <div className="description-section">
                <h2 className="description-title">Описание грунта</h2>
                <p className="description-text">
                  Глина мягкопластичная — слабый связный грунт с высокой
                  влажностью и низкой несущей способностью. Характеризуется
                  значительными деформациями под нагрузкой и требует
                  увеличенной длины или количества свай при расчёте фундамента.
                </p>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
