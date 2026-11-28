import { NextResponse } from "next/server";

type HealthBody = {
  status: "ok";
};

/** Liveness probe for the web BFF. */
export function GET(): NextResponse<HealthBody> {
  return NextResponse.json({ status: "ok" });
}
