import { NextResponse, type NextRequest } from "next/server";

const localHost = /^(?:localhost|127\.0\.0\.1|\[::1\])(?::[0-9]{1,5})?$/i;

export function proxy(request: NextRequest) {
  if (!localHost.test(request.headers.get("host") ?? "")) {
    return new NextResponse("Invalid host header", { status: 400 });
  }
  return NextResponse.next();
}
