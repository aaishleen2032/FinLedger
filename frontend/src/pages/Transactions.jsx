import { useState } from "react";
import { useSearchParams, Link, useLocation } from "react-router-dom";
import { Plus, Upload, Download } from "lucide-react";
import { Heading, Loading, Table, Action } from "../components/UI";
import { Editor, RowActions } from "../components/Editor";
import Category from "../components/Category";
import Statement from "../components/Statement";
import { dateText, money, today } from "../services/format";
import api, { useData } from "../services/api";

const defaults = { sort: "newest", page: 1 };

async function download() {
  const { data } = await api.get("/export.csv", { responseType: "blob" });
  const link = document.createElement("a");
  link.href = URL.createObjectURL(data);
  link.download = "finledger.csv";
  link.click();
  URL.revokeObjectURL(link.href);
}
export default function Transactions({ user }) {
  const { state } = useLocation();
  const [params, setParams] = useSearchParams();
  const [edit, set] = useState(() =>
      params.has("add") && !user.demo ? {} : null,
    ),
    [upload, show] = useState(false);
  const [filters, filter] = useState({ ...defaults, ...state }),
    [refresh, update] = useState(0);
  const { data: accounts, error: failure } = useData("/accounts");
  const { data, error } = useData(
    "/transactions?" + new URLSearchParams(filters),
    refresh,
  );
  function change(key, value) {
    const next = { ...filters, page: 1, [key]: value };
    if (!value) delete next[key];
    filter(next);
  }
  function reload() {
    update((x) => x + 1);
    filter(defaults);
  }
  async function save({ kind, ...values }) {
    if (edit.id)
      await api.put("/transactions/" + edit.kind + "/" + edit.id, values);
    else await api.post("/transactions/" + kind, values);
    reload();
  }
  if (!accounts) return <Loading error={failure} />;
  const fields = [
    ...(!edit?.id
      ? [["kind", "Type", ["expense", "income"], { initial: "expense" }]]
      : []),
    ["amount", "Amount (₹)", "number", { min: 0.01 }],
    ["category", "Category", "text", { list: "category-list" }],
    ["date", "Transaction date", "date", { initial: today() }],
    [
      "account_id",
      "Account",
      accounts.map((a) => [a.id, a.name]),
      { initial: accounts[0]?.id },
    ],
    ["method", "Payment method", "text", { initial: "UPI" }],
    ["description", "Description", "text", { required: false, maxLength: 300 }],
  ];
  return (
    <>
      <Heading
        title="Transactions"
        sub={
          user.demo ? "Demo workspace" : "Income and expenses across all accounts"
        }
      >
        {Object.keys(filters).some(
          (key) => filters[key] !== defaults[key] && key !== "page",
        ) && (
          <button className="plain" onClick={() => filter(defaults)}>
            Clear filters
          </button>
        )}
        <Action variant="secondary" run={download}>
          <Download />
          Export
        </Action>
        {!user.demo && accounts.length > 0 && (
          <>
            <button className="secondary" onClick={() => show(true)}>
              <Upload />
              Import CSV
            </button>
            <button onClick={() => set({})}>
              <Plus />
              Add transaction
            </button>
          </>
        )}
      </Heading>
      {!accounts.length && (
        <p>
          <Link to="/accounts">Create an account</Link> to start recording
          transactions.
        </p>
      )}
      <section className="panel">
        <div className="filters">
          <label>
            Search
            <input
              type="search"
              placeholder="Description, category…"
              value={filters.q || ""}
              onChange={(e) => change("q", e.target.value)}
            />
          </label>
          <label>
            Type
            <select
              value={filters.kind || ""}
              onChange={(e) => change("kind", e.target.value)}
            >
              <option value="">All types</option>
              <option value="income">Income</option>
              <option value="expense">Expense</option>
            </select>
          </label>
          <label>
            Category
            <input
              list="category-list"
              placeholder="All categories"
              value={filters.category || ""}
              onChange={(e) => change("category", e.target.value)}
            />
          </label>
          <datalist id="category-list">
            {data?.categories.map((c) => (
              <option key={c} value={c} />
            ))}
          </datalist>
          {["start", "end"].map((k) => (
            <label key={k}>
              {k === "start" ? "From" : "To"}
              <input
                type="date"
                value={filters[k] || ""}
                onChange={(e) => change(k, e.target.value)}
              />
            </label>
          ))}
          <label>
            Sort
            <select
              value={filters.sort}
              onChange={(e) => change("sort", e.target.value)}
            >
              {["newest", "oldest", "highest", "lowest"].map((x) => (
                <option key={x}>{x}</option>
              ))}
            </select>
          </label>
        </div>
        {data ? (
          <>
            <Table
              labels={[
                "Date",
                "Description",
                "Category",
                "Account",
                "Method",
                "Amount",
                ...(user.demo ? [] : ["Actions"]),
              ]}
              rows={data.items.map((r) => [
                dateText(r.date),
                r.description || "—",
                <span className="type">
                  <Category name={r.category} />
                  {r.category}
                </span>,
                accounts.find((a) => a.id === r.account_id)?.name,
                r.method,
                <b className={r.kind}>
                  {r.kind === "income" ? "+" : "−"}
                  {money(r.amount)}
                </b>,
                ...(user.demo
                  ? []
                  : [
                      <RowActions
                        edit={() => set(r)}
                        remove={async () => {
                          await api.delete(
                            "/transactions/" + r.kind + "/" + r.id,
                          );
                          reload();
                        }}
                      />,
                    ]),
              ])}
              empty={
                data.categories.length
                  ? "No matches. Try clearing a filter."
                  : "Start by adding your first income or expense."
              }
            />
            <div className="line pagination">
              <small>
                {data.total} records · Page {filters.page}
              </small>
              <div className="actions">
                <button
                  className="secondary"
                  disabled={filters.page === 1}
                  onClick={() => change("page", filters.page - 1)}
                >
                  Previous
                </button>
                <button
                  className="secondary"
                  disabled={filters.page * 20 >= data.total}
                  onClick={() => change("page", filters.page + 1)}
                >
                  Next
                </button>
              </div>
            </div>
          </>
        ) : (
          <Loading error={error} />
        )}
      </section>
      {edit && accounts.length > 0 && (
        <Editor
          title={edit.id ? "Edit " + edit.kind : "Add transaction"}
          fields={fields}
          item={edit}
          close={() => {
            set(null);
            setParams({}, { replace: true });
          }}
          save={save}
        />
      )}
      {upload && (
        <Statement
          accounts={accounts}
          reload={reload}
          close={() => show(false)}
        />
      )}
    </>
  );
}
