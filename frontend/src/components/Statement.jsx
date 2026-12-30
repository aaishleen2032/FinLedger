import { useState } from "react";
import { Modal, Action, Table } from "./UI";
import api, { message } from "../services/api";
const fields = ["date", "kind", "category", "amount", "method", "description"];
export default function Statement({ close, accounts, reload }) {
  const [account, setAccount] = useState(accounts[0]?.id),
    [content, setContent] = useState(""),
    [mapping, setMapping] = useState({}),
    [result, setResult] = useState(),
    [error, fail] = useState(""),
    [columns, headers] = useState([]);
  async function send(action, text = content, map = mapping) {
    const { data } = await api.post("/statements/" + action, {
      account_id: account,
      content: text,
      mapping: map,
    });
    setResult(data);
    headers(data.columns);
    if (data.committed) {
      reload();
      close();
    }
  }
  async function file(e) {
    fail("");
    setResult();
    headers([]);
    setMapping({});
    setContent("");
    const f = e.target.files[0];
    if (!f) return;
    if (f.size > 500000) {
      fail("Choose a CSV under 500 KB.");
      return;
    }
    const text = await f.text();
    setContent(text);
    try {
      await send("preview", text, {});
    } catch (err) {
      fail(message(err));
    }
  }
  return (
    <Modal title="Import statement" close={close}>
      <p>
        One account per file. Use a header row, YYYY-MM-DD, income or expense,
        category and positive INR amounts. Method and description are optional.
        Up to 2,000 rows.
      </p>
      <div className="fields">
        <label>
          Account
          <select
            value={account}
            onChange={(e) => {
              setAccount(e.target.value);
              setResult();
            }}
          >
            {accounts.map((a) => (
              <option key={a.id} value={a.id}>
                {a.name}
              </option>
            ))}
          </select>
        </label>
        <label>
          CSV file
          <input type="file" accept=".csv,text/csv" onChange={file} />
        </label>
      </div>
      {error && <p role="alert">{error}</p>}
      {columns.length > 0 && (
        <>
          <h3>Column mapping</h3>
          <div className="fields">
            {fields.map((k) => (
              <label key={k}>
                {k}
                <select
                  value={mapping[k] || k}
                  onChange={(e) => {
                    setMapping({ ...mapping, [k]: e.target.value });
                    setResult();
                  }}
                >
                  {!columns.includes(k) && (
                    <option value={k}>Choose column</option>
                  )}
                  {columns.map((col) => (
                    <option key={col}>{col}</option>
                  ))}
                </select>
              </label>
            ))}
          </div>
          {result && (
            <>
              <Table
                labels={fields}
                rows={result.preview.map((r) => fields.map((k) => r[k]))}
              />
              <p>
                {result.count} valid rows · {result.errors.length} errors
              </p>
              <div className="errors">
                {result.errors.map((r) => (
                  <div key={r.row}>
                    Row {r.row} — {r.reason}
                  </div>
                ))}
              </div>
            </>
          )}
          <div className="actions end">
            <Action variant="secondary" run={() => send("preview")}>
              Preview
            </Action>
            <Action
              disabled={!result?.count || !!result.errors.length}
              run={() => send("import")}
            >
              Import all
            </Action>
          </div>
        </>
      )}
    </Modal>
  );
}
