// Own names for templates and batches, and correcting a row.
import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { HttpResponse, http } from "msw";
import { describe, expect, it } from "vitest";

import { renderApp } from "../helpers";
import { IDS, batch, row, rowsPage, template } from "../mocks/data";
import { server } from "../mocks/server";

const mp4 = () => new File(["video"], "intro.mp4", { type: "video/mp4" });

function nameCheck() {
  return http.get("*/templates/display-name", ({ request }) => {
    const name = new URL(request.url).searchParams.get("name");
    return HttpResponse.json(
      name === "Rahul"
        ? { available: false, suggestions: ["Rahul 2", "Rahul 3"] }
        : { available: true, suggestions: [] },
    );
  });
}

describe("template dropdown name", () => {
  it("is a second field, and a taken name offers free ones to click", async () => {
    let seen: Record<string, string> = {};
    server.use(
      nameCheck(),
      http.post("*/templates", async ({ request }) => {
        const form = await request.formData();
        seen = {
          word: String(form.get("original_name")),
          shown: String(form.get("display_name")),
        };
        return HttpResponse.json(template({ id: IDS.template }), {
          status: 201,
        });
      }),
    );
    renderApp("/templates");
    await userEvent.click(
      await screen.findByRole("button", { name: "New template" }),
    );
    await userEvent.upload(screen.getByLabelText("Template video"), mp4(), {
      applyAccept: false,
    });
    await userEvent.type(screen.getByLabelText("Word to replace"), "Rahul");
    const submit = screen.getByRole("button", { name: "Upload template" });
    expect(submit).toBeDisabled();
    await userEvent.type(
      screen.getByLabelText("Name in the dropdown"),
      "Rahul",
    );
    await userEvent.click(
      await screen.findByRole("button", { name: "Rahul 2" }),
    );
    await waitFor(() => expect(submit).toBeEnabled());
    await userEvent.click(submit);
    await waitFor(() =>
      expect(seen).toEqual({ word: "Rahul", shown: "Rahul 2" }),
    );
  });

  it("is shown on the card, and can be changed there", async () => {
    let sent: unknown;
    server.use(
      nameCheck(),
      http.get("*/templates", () =>
        HttpResponse.json({
          templates: [template({ display_name: "Diwali offer" })],
        }),
      ),
      http.put("*/templates/:id/display-name", async ({ request }) => {
        sent = await request.json();
        return HttpResponse.json(template({ display_name: "Holi" }));
      }),
    );
    renderApp("/templates");
    expect(
      await screen.findByRole("heading", { name: "Diwali offer" }),
    ).toBeInTheDocument();
    expect(screen.getByText("Replaces “Rahul”")).toBeInTheDocument();
    await userEvent.click(
      screen.getByRole("button", { name: "Rename template" }),
    );
    const field = screen.getByLabelText("Name in the dropdown");
    await userEvent.clear(field);
    await userEvent.type(field, "Holi");
    await userEvent.click(screen.getByRole("button", { name: "Save name" }));
    await waitFor(() => expect(sent).toEqual({ display_name: "Holi" }));
  });
});

function completed(rowOver: Record<string, unknown> = {}) {
  return [
    http.get("*/batches/:id", () =>
      HttpResponse.json(batch({ status: "COMPLETED" })),
    ),
    http.get("*/batches/:id/rows", () =>
      HttpResponse.json(
        rowsPage([
          row(1, {
            status: "COMPLETED",
            has_video: true,
            name: "Asha",
            ...rowOver,
          }),
        ]),
      ),
    ),
  ];
}

describe("editing a row", () => {
  it("warns that the video is replaced and sends the new values", async () => {
    let sent: unknown;
    server.use(
      ...completed({ voter_id: "V1", spoken_name: "आशा" }),
      http.put("*/batches/:id/rows/:row", async ({ request }) => {
        sent = await request.json();
        return HttpResponse.json(row(1));
      }),
    );
    renderApp(`/batches/${IDS.batch}`);
    await userEvent.click(
      await screen.findByRole("button", { name: "Edit row 1" }),
    );
    const dialog = screen.getByRole("dialog", { name: "Edit row" });
    expect(within(dialog).getByText(/replaces the video/)).toBeInTheDocument();
    const name = within(dialog).getByLabelText("Name");
    await userEvent.clear(name);
    await userEvent.type(name, "Usha");
    // the old spoken name belonged to the old name
    expect(within(dialog).getByLabelText("Spoken name")).toHaveValue("");
    await userEvent.click(
      within(dialog).getByRole("button", { name: "Save row" }),
    );
    await waitFor(() =>
      expect(sent).toEqual({ name: "Usha", voter_id: "V1", spoken_name: null }),
    );
    await waitFor(() =>
      expect(screen.queryByRole("dialog")).not.toBeInTheDocument(),
    );
  });

  it("shows why the server refused and keeps the dialog open", async () => {
    server.use(
      ...completed(),
      http.put("*/batches/:id/rows/:row", () =>
        HttpResponse.json(
          {
            code: "ROW_ID_TAKEN",
            message: "Another row in this batch already has this ID.",
          },
          { status: 409 },
        ),
      ),
    );
    renderApp(`/batches/${IDS.batch}`);
    await userEvent.click(
      await screen.findByRole("button", { name: "Edit row 1" }),
    );
    await userEvent.click(screen.getByRole("button", { name: "Save row" }));
    expect(await screen.findByRole("alert")).toHaveTextContent(
      "already has this ID",
    );
    expect(screen.getByRole("dialog")).toBeInTheDocument();
  });

  it("is not offered while the batch is running", async () => {
    server.use(
      http.get("*/batches/:id/rows", () =>
        HttpResponse.json(rowsPage([row(1)])),
      ),
    );
    renderApp(`/batches/${IDS.batch}`);
    expect(await screen.findByText("Rows")).toBeInTheDocument();
    await screen.findByRole("table");
    expect(
      screen.queryByRole("button", { name: "Edit row 1" }),
    ).not.toBeInTheDocument();
  });
});

describe("batch name", () => {
  it("can be set from the batch page", async () => {
    let sent: unknown;
    server.use(
      http.patch("*/batches/:id", async ({ request }) => {
        sent = await request.json();
        return HttpResponse.json(batch({ title: "Ward 4" }));
      }),
    );
    renderApp(`/batches/${IDS.batch}`);
    await userEvent.click(
      await screen.findByRole("button", { name: "Rename batch" }),
    );
    await userEvent.type(screen.getByLabelText("Batch name"), "Ward 4");
    await userEvent.click(screen.getByRole("button", { name: "Save name" }));
    await waitFor(() => expect(sent).toEqual({ title: "Ward 4" }));
  });
});
