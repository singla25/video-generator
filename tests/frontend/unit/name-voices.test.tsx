// Listen to every name before the batch starts.
import { act, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { HttpResponse, http } from "msw";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { SpellingReview } from "../../../frontend/src/pages/wizard/SpellingReview";
import { STALLED_MS } from "../../../frontend/src/pages/wizard/useNameVoices";
import { renderWithProviders, setCsrfCookie } from "../helpers";
import { IDS, row, rowsPage } from "../mocks/data";
import { server } from "../mocks/server";

const NAMES: Record<number, string> = {
  2: "Preview Person",
  3: "Kabir",
  4: "Meena",
};
let ready: Set<number>;
let sent: unknown[];
let played: string[];
let play: () => Promise<void>;

/** A small stand-in for the API: row 2 is the preview row, so it is never listed. */
function serve() {
  const answer = (numbers: number[]) => ({
    voices: numbers
      .filter((n) => n !== 2)
      .map((n) => ({ row_number: n, ready: ready.has(n) })),
  });
  server.use(
    http.get("*/batches/:id/rows", () =>
      HttpResponse.json(
        rowsPage(
          [2, 3, 4].map((n) =>
            row(n, { status: "QUEUED", name: NAMES[n], spoken_name: null }),
          ),
        ),
      ),
    ),
    http.get("*/batches/:id/voices", ({ request }) =>
      HttpResponse.json(
        answer(new URL(request.url).searchParams.getAll("row").map(Number)),
      ),
    ),
    http.post("*/batches/:id/voices", async ({ request }) => {
      const body = (await request.json()) as {
        row_numbers: number[];
        again: boolean;
      };
      sent.push(body);
      if (body.again) body.row_numbers.forEach((n) => ready.delete(n));
      return HttpResponse.json(answer(body.row_numbers), { status: 202 });
    }),
  );
}

async function open() {
  setCsrfCookie();
  renderWithProviders(<SpellingReview batchId={IDS.batch} />);
  const user = userEvent.setup({ advanceTimers: vi.advanceTimersByTime });
  await user.click(
    screen.getByRole("button", { name: "Check and listen to the names" }),
  );
  const listen = await screen.findByRole("button", {
    name: "Listen to these names",
  });
  return { user, listen };
}

beforeEach(() => {
  ready = new Set();
  sent = [];
  played = [];
  play = () => Promise.resolve();
  vi.useFakeTimers({ shouldAdvanceTime: true });
  vi.stubGlobal(
    "Audio",
    class {
      constructor(readonly src: string) {}
      pause() {}
      play() {
        played.push(this.src);
        return play();
      }
    },
  );
  serve();
});
afterEach(() => {
  vi.useRealTimers();
  vi.unstubAllGlobals();
});

describe("listening to names", () => {
  it("has the page spoken, shows progress and plays a name", async () => {
    const { user, listen } = await open();
    expect(screen.queryByRole("button", { name: /^Play/ })).toBeNull();
    await user.click(listen);
    expect(
      await screen.findByRole("img", { name: "Getting Kabir ready" }),
    ).toBeInTheDocument();
    expect(sent).toEqual([{ row_numbers: [2, 3, 4], again: false }]);
    expect(listen).toBeDisabled();
    ready.add(3);
    await user.click(
      await screen.findByRole(
        "button",
        { name: "Play Kabir" },
        { timeout: 4000 },
      ),
    );
    expect(played).toEqual([
      expect.stringContaining(`/batches/${IDS.batch}/rows/3/voice`),
    ]);
    expect(screen.getByRole("status")).toHaveTextContent(
      "1 of 2 can be played.",
    );
    ready.add(4);
    await screen.findByRole(
      "button",
      { name: "Play Meena" },
      { timeout: 4000 },
    );
    expect(screen.getByRole("status")).toHaveTextContent(
      "2 of 2 can be played.",
    );
  });

  it("shows no control for the preview row", async () => {
    ready = new Set([3, 4]);
    await open();
    await screen.findByRole("button", { name: "Play Kabir" });
    expect(
      screen.queryByRole("button", { name: "Play Preview Person" }),
    ).toBeNull();
  });

  it("says a name again and waits for the new audio", async () => {
    ready = new Set([3, 4]);
    const { user } = await open();
    await user.click(
      await screen.findByRole("button", { name: "Say Kabir again" }),
    );
    expect(
      await screen.findByRole("img", { name: "Getting Kabir ready" }),
    ).toBeInTheDocument();
    expect(sent).toEqual([{ row_numbers: [3], again: true }]);
    expect(
      screen.getByRole("button", { name: "Play Meena" }),
    ).toBeInTheDocument();
    ready.add(3);
    await screen.findByRole(
      "button",
      { name: "Play Kabir" },
      { timeout: 4000 },
    );
  });

  it("a corrected spelling can be spoken anew", async () => {
    ready = new Set([3, 4]);
    server.use(
      http.put("*/batches/:id/rows/3/spoken-name", () => {
        ready.delete(3);
        return HttpResponse.json({});
      }),
    );
    const { user, listen } = await open();
    await screen.findByRole("button", { name: "Play Kabir" });
    expect(listen).toBeDisabled();
    await user.type(
      screen.getByRole("textbox", { name: "Spoken name for Kabir" }),
      "कबीर",
    );
    await user.click(
      screen.getByRole("button", { name: "Save spelling for Kabir" }),
    );
    await waitFor(() =>
      expect(screen.queryByRole("button", { name: "Play Kabir" })).toBeNull(),
    );
    expect(
      screen.queryByRole("img", { name: "Getting Kabir ready" }),
    ).toBeNull();
    expect(listen).toBeEnabled();
  });

  it("stops waiting and says so when nothing more becomes ready", async () => {
    const { user, listen } = await open();
    await user.click(listen);
    await screen.findByRole("img", { name: "Getting Kabir ready" });
    await act(() => vi.advanceTimersByTimeAsync(STALLED_MS + 1000));
    expect(await screen.findByRole("alert")).toHaveTextContent(
      "still not ready",
    );
    expect(listen).toBeEnabled();
  });

  it("shows why names cannot be spoken", async () => {
    server.use(
      http.post("*/batches/:id/voices", () =>
        HttpResponse.json(
          {
            code: "VOICES_UNAVAILABLE",
            message: "Names can only be heard first on this computer.",
          },
          { status: 409 },
        ),
      ),
    );
    const { user, listen } = await open();
    await user.click(listen);
    expect(await screen.findByRole("alert")).toHaveTextContent(
      "only be heard first",
    );
  });

  it("says when a name could not be played", async () => {
    ready = new Set([3]);
    play = () => Promise.reject(new Error("gone"));
    const { user } = await open();
    await user.click(await screen.findByRole("button", { name: "Play Kabir" }));
    expect(await screen.findByRole("alert")).toHaveTextContent(
      "could not be played",
    );
  });
});
