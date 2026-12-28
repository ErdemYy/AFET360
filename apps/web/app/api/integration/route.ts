import { integrationSummary } from "../../../lib/integration";

export async function GET(request: Request) {
  const signal = AbortSignal.any([request.signal, AbortSignal.timeout(8000)]);
  return Response.json(await integrationSummary(signal), { headers: { "Cache-Control": "no-store" } });
}
