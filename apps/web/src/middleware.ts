import { NextResponse, type NextRequest } from "next/server";
import { getToken } from "next-auth/jwt";

const PUBLIC_EXACT_PATHS = new Set<string>(["/", "/api/health"]);
const PUBLIC_PREFIX_PATHS = ["/api/auth/"];

export function isPublicPath(pathname: string): boolean {
  if (PUBLIC_EXACT_PATHS.has(pathname)) {
    return true;
  }
  return PUBLIC_PREFIX_PATHS.some((prefix) => pathname.startsWith(prefix));
}

function unauthorizedApiResponse(): NextResponse {
  return NextResponse.json(
    {
      error: {
        code: "UNAUTHORIZED",
        message: "Authentication required",
        details: {},
      },
    },
    { status: 401 },
  );
}

export async function middleware(request: NextRequest): Promise<NextResponse> {
  const { pathname, search } = request.nextUrl;

  if (isPublicPath(pathname)) {
    return NextResponse.next();
  }

  const secret = process.env.AUTH_SECRET;
  if (!secret || secret.length < 32) {
    if (pathname.startsWith("/api/")) {
      return NextResponse.json(
        {
          error: {
            code: "AUTH_CONFIG_ERROR",
            message: "AUTH_SECRET environment variable is not configured",
            details: {},
          },
        },
        { status: 500 },
      );
    }
    return new NextResponse("Authentication configuration error", { status: 500 });
  }

  const secureCookie =
    request.nextUrl.protocol === "https:" ||
    request.headers.get("x-forwarded-proto") === "https";

  const token = await getToken({
    req: request,
    secret,
    secureCookie,
  });

  if (!token) {
    if (pathname.startsWith("/api/")) {
      return unauthorizedApiResponse();
    }
    const loginUrl = new URL("/", request.url);
    loginUrl.searchParams.set("auth", "signin");
    loginUrl.searchParams.set("callbackUrl", `${pathname}${search}`);
    return NextResponse.redirect(loginUrl);
  }

  return NextResponse.next();
}

export const config = {
  matcher: ["/((?!_next/static|_next/image|favicon.ico).*)"],
};
