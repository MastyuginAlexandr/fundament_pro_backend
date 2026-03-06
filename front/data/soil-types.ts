export interface SoilType {
  id: string;
  name: string;
  resistance: string;
  image: string;
}

export const soilTypes: SoilType[] = [
  {
    id: "soft-clay",
    name: "Глина мягкопластичная",
    resistance: "R = 150 кПа",
    image: "https://api.builder.io/api/v1/image/assets/TEMP/4a0beeb7a1b8288b571290b78bc9d2204c9a72cb?width=774",
  },
  {
    id: "hard-clay",
    name: "Глина твёрдая",
    resistance: "R = 250 кПа",
    image: "https://api.builder.io/api/v1/image/assets/TEMP/101eff816090d54542ba684159633c2ba756d41b?width=774",
  },
  {
    id: "hard-loam",
    name: "Суглинок твёрдый",
    resistance: "R = 280 кПа",
    image: "https://api.builder.io/api/v1/image/assets/TEMP/f505a6b2dc18a2b049f91301a2df1602ebfa854f?width=774",
  },
  {
    id: "medium-sand",
    name: "Песок средней плотности",
    resistance: "R = 300 кПа",
    image: "https://api.builder.io/api/v1/image/assets/TEMP/8e28385e61b5dcb911a18b22c6ca740896493cac?width=774",
  },
  {
    id: "dense-sand",
    name: "Песок плотный",
    resistance: "R = 400 кПа",
    image: "https://api.builder.io/api/v1/image/assets/TEMP/8e1f1283cbd38cc8761f28535475e87382753bc4?width=774",
  },
];
