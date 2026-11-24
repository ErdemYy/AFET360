import type {
  ForecastHorizon,
  GeoPoint,
  ObservationLabel,
  ResearchPrediction,
} from "../../packages/contracts/scientific";

export const horizon: ForecastHorizon = 48;
export const unknownObservation: ObservationLabel = "UNKNOWN";
export const point: GeoPoint = {type: "Point", coordinates: [28.36, 37.22]};

export function score(prediction: ResearchPrediction): number | null | undefined {
  return prediction.predicted_value;
}

// @ts-expect-error Only the research horizons are supported.
export const badHorizon: ForecastHorizon = 12;
// @ts-expect-error A Point has exactly longitude and latitude.
export const badPoint: GeoPoint = {type: "Point", coordinates: [28.36, 37.22, 0]};
// @ts-expect-error A generic negative label would discard coverage evidence.
export const badLabel: ObservationLabel = "NEGATIVE";
