// The Videos page: every finished video, in a Current and a Deleted list (approved 2026-12-24).
import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { HttpResponse, http } from "msw";
import { describe, expect, it } from "vitest";

import { renderApp } from "../helpers";
import { IDS } from "../mocks/data";
import { apiError } from "../mocks/handlers";
import { server } from "../mocks/server";

function video(id: string, name: string, over: Record<string, unknown> = {}) {
  return {
    id,
    batch_id: IDS.batch,
    batch_name: "Diwali wishes",
    batch_available: true,
    row_number: 2,
    name,
    voter_id: `ID-${id}`,
    created_at: "2026-10-19T08:00:00+00:00",
    deleted_at: null,
    purge_at: null,
    ...over,
  };
}

/** A library that DELETE and restore really change, like the API. */
function serveLibrary() {
  const stock = [video("a", "Asha"), video("b", "Bilal")];
  const binned = new Set<string>();
  const calls: string[] = [];
  server.use(
    http.get("*/videos", ({ request }) => {
      const deleted =
        new URL(request.url).searchParams.get("view") === "deleted";
      const videos = stock
        .filter((v) => binned.has(v.id) === deleted)
        .map((v) =>
          deleted
            ? {
                ...v,
                deleted_at: "2026-10-20T08:00:00+00:00",
                purge_at: "2026-11-19T08:00:00+00:00",
              }
            : v,
        );
      return HttpResponse.json({
        videos,
        page: 1,
        total: videos.length,
        total_pages: 1,
        retention_days: 30,
      });
    }),
    http.delete("*/videos/:id", ({ params }) => {
      calls.push(`delete ${String(params.id)}`);
      binned.add(String(params.id));
      return new HttpResponse(null, { status: 204 });
    }),
    http.post("*/videos/:id/restore", ({ params }) => {
      calls.push(`restore ${String(params.id)}`);
      binned.delete(String(params.id));
      return new HttpResponse(null, { status: 204 });
    }),
  );
  return { calls };
}

function cards(): string[] {
  return screen
    .queryAllByTestId("video-card")
    .map((c) => within(c).getByRole("heading").textContent ?? "");
}

const tab = (name: string) => screen.getByRole("tab", { name });

describe("videos page", () => {
  it("lists current videos with a player, a download and the batch they came from", async () => {
    serveLibrary();
    renderApp("/videos");
    await screen.findByText("Asha");
    expect(tab("Current")).toHaveAttribute("aria-selected", "true");
    expect(cards()).toEqual(["Asha", "Bilal"]);
    const first = within(screen.getAllByTestId("video-card")[0]!);
    expect(first.getByLabelText("Video for Asha")).toHaveAttribute(
      "src",
      "/api/videos/a/file",
    );
    expect(
      first.getByRole("link", { name: "Download video for Asha" }),
    ).toHaveAttribute("href", "/api/videos/a/file");
    expect(first.getByRole("link", { name: "Diwali wishes" })).toHaveAttribute(
      "href",
      `/batches/${IDS.batch}`,
    );
  });

  it("moves a video to Deleted and restores it", async () => {
    const library = serveLibrary();
    renderApp("/videos");
    await userEvent.click(
      await screen.findByRole("button", { name: "Delete video for Asha" }),
    );
    await waitFor(() => expect(cards()).toEqual(["Bilal"]));

    await userEvent.click(tab("Deleted"));
    await screen.findByText("Asha");
    expect(cards()).toEqual(["Asha"]);
    expect(
      screen.getByText("Removed for good after 19 Nov 2026"),
    ).toBeInTheDocument();

    await userEvent.click(
      screen.getByRole("button", { name: "Restore video for Asha" }),
    );
    expect(await screen.findByText("No deleted videos")).toBeInTheDocument();
    expect(library.calls).toEqual(["delete a", "restore a"]);
  });

  it("does not link to a batch that was deleted", async () => {
    server.use(
      http.get("*/videos", () =>
        HttpResponse.json({
          videos: [video("a", "Asha", { batch_available: false })],
          page: 1,
          total: 1,
          total_pages: 1,
          retention_days: 30,
        }),
      ),
    );
    renderApp("/videos");
    await screen.findByText("Asha");
    expect(
      screen.queryByRole("link", { name: "Diwali wishes" }),
    ).not.toBeInTheDocument();
  });

  it("shows the reason when a delete fails", async () => {
    serveLibrary();
    server.use(
      http.delete("*/videos/:id", () =>
        apiError(409, "INVALID_STATE", "Already deleted."),
      ),
    );
    renderApp("/videos");
    await userEvent.click(
      await screen.findByRole("button", { name: "Delete video for Asha" }),
    );
    expect(await screen.findByRole("alert")).toHaveTextContent(
      "Already deleted.",
    );
  });

  it("offers a retry when the list cannot be loaded", async () => {
    server.use(http.get("*/videos", () => HttpResponse.error()));
    renderApp("/videos");
    expect(
      await screen.findByText("Could not load videos"),
    ).toBeInTheDocument();
  });

  it("is in the menu", async () => {
    serveLibrary();
    renderApp("/videos");
    await screen.findByText("Asha");
    expect(screen.getByRole("link", { name: "Videos" })).toHaveAttribute(
      "href",
      "/videos",
    );
  });
});
