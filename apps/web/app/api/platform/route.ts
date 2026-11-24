import { getStatus } from "../../../lib/api";

export const dynamic = "force-dynamic";

export async function GET() {
  const status = await getStatus(process.env.AFET360_WEB_API_BASE_URL);
  return Response.json(status, { headers: { "Cache-Control": "no-store" } });
}
