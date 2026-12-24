// Log out from the header. Cases: ends the session and shows the login screen (positive),
// stays put and says why when the server refuses (negative).
import { screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { HttpResponse, http } from "msw";
import { describe, expect, it } from "vitest";

import { CSRF, renderApp } from "../helpers";
import { apiError } from "../mocks/handlers";
import { server } from "../mocks/server";

describe("log out", () => {
  it("ends the session with the CSRF token and shows the login screen", async () => {
    let token: string | null = null;
    server.use(
      http.post("*/auth/logout", ({ request }) => {
        token = request.headers.get("X-CSRF-Token");
        return HttpResponse.json({ status: "logged_out" });
      }),
    );
    renderApp("/");
    await userEvent.click(
      await screen.findByRole("button", { name: "Log out" }),
    );
    expect(
      await screen.findByRole("button", { name: "Log in" }),
    ).toBeInTheDocument();
    expect(token).toBe(CSRF);
  });

  it("stays on the page and says so when logging out fails", async () => {
    server.use(
      http.post("*/auth/logout", () =>
        apiError(503, "DB_UNAVAILABLE", "Not reachable."),
      ),
    );
    renderApp("/");
    await userEvent.click(
      await screen.findByRole("button", { name: "Log out" }),
    );
    expect(await screen.findByText("Not reachable.")).toBeInTheDocument();
    expect(
      screen.queryByRole("button", { name: "Log in" }),
    ).not.toBeInTheDocument();
  });
});
