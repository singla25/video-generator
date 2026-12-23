// BL-13: check and correct spoken spellings before the batch starts.
import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { HttpResponse, http } from "msw";
import { describe, expect, it } from "vitest";

import { SpellingReview } from "../../../frontend/src/pages/wizard/SpellingReview";
import { renderWithProviders, setCsrfCookie } from "../helpers";
import { IDS, row, rowsPage } from "../mocks/data";
import { server } from "../mocks/server";

function open() {
  setCsrfCookie();
  renderWithProviders(<SpellingReview batchId={IDS.batch} />);
  return userEvent.click(
    screen.getByRole("button", { name: "Check and listen to the names" }),
  );
}

function rows() {
  server.use(
    http.get("*/batches/:id/voices", () => HttpResponse.json({ voices: [] })),
    http.get("*/batches/:id/rows", () =>
      HttpResponse.json(
        rowsPage([
          row(3, { status: "QUEUED", name: "Kabir", spoken_name: "कबीर" }),
        ]),
      ),
    ),
  );
}

describe("SpellingReview", () => {
  it("shows each waiting row with its spelling and saves a correction", async () => {
    rows();
    let sent: unknown;
    server.use(
      http.put("*/batches/:id/rows/3/spoken-name", async ({ request }) => {
        sent = await request.json();
        return HttpResponse.json({});
      }),
    );
    await open();
    const field = await screen.findByRole("textbox", {
      name: "Spoken name for Kabir",
    });
    expect(field).toHaveValue("कबीर");
    await userEvent.clear(field);
    await userEvent.type(field, "काबिर");
    await userEvent.click(
      screen.getByRole("button", { name: "Save spelling for Kabir" }),
    );
    await waitFor(() => expect(sent).toEqual({ spoken_name: "काबिर" }));
  });

  it("shows why a correction was refused", async () => {
    rows();
    server.use(
      http.put("*/batches/:id/rows/3/spoken-name", () =>
        HttpResponse.json(
          { code: "INVALID_STATE", message: "Not allowed now." },
          { status: 409 },
        ),
      ),
    );
    await open();
    const field = await screen.findByRole("textbox", {
      name: "Spoken name for Kabir",
    });
    await userEvent.type(field, "x");
    await userEvent.click(
      screen.getByRole("button", { name: "Save spelling for Kabir" }),
    );
    expect(await screen.findByRole("alert")).toHaveTextContent(
      "Not allowed now.",
    );
  });
});
