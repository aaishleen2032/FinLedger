import { useState } from "react";
import { Pencil, Trash2, Plus } from "lucide-react";
import Category from "./Category";
import { Fields, Modal, Table, Action, Loading, Empty, Progress } from "./UI";
import api, { useData, message } from "../services/api";
import { dateText, money, pct } from "../services/format";

function PlanCards({ items, goals, warnings, actions }) {
  return (
    <div className="plans">
      {items.map((r) => {
        const value = goals ? r.progress : r.utilization;
        const warning = !goals && warnings ? r.warning : Infinity;
        const name = goals ? r.name : r.category;
        return (
          <article key={r.id}>
            <div className="line">
              <h3>
                <Category name={name} goal={goals} />
                {name}
              </h3>
              {actions(r)}
            </div>
            <div className="line">
              <strong>{money(goals ? r.current_amount : r.spent)}</strong>
              <small>of {money(goals ? r.target_amount : r.amount)}</small>
            </div>
            <Progress value={value} warning={warning} />
            <div className="line">
              <b className={+value >= warning ? "danger" : ""}>
                {pct(value)}
                {+value >= warning ? " · Warning" : ""}
              </b>
              <small>
                {goals
                  ? "Due " + dateText(r.target_date)
                  : money(r.remaining) + " left"}
              </small>
            </div>
            <p>
              {goals
                ? Number(r.monthly) > 0
                  ? money(r.monthly) + " needed monthly"
                  : "Target reached"
                : warnings
                  ? "Warn at " + r.warning + "%"
                  : "Warnings off"}
            </p>
          </article>
        );
      })}
    </div>
  );
}

export function Editor({ title, fields, item = {}, close, save }) {
  const [values, set] = useState(() =>
    Object.fromEntries(
      fields.map(([key, , , opts]) => [key, item[key] ?? opts?.initial ?? ""]),
    ),
  );
  const [busy, wait] = useState(false);
  const [error, fail] = useState("");
  async function submit(e) {
    e.preventDefault();
    wait(true);
    fail("");
    try {
      await save(values);
      close();
    } catch (err) {
      fail(message(err));
    } finally {
      wait(false);
    }
  }
  return (
    <Modal title={title} close={close}>
      <form onSubmit={submit}>
        <Fields
          fields={fields.map(([k, l, t, options = {}]) => {
            const opts = { ...options };
            delete opts.initial;
            return [k, l, t, opts];
          })}
          values={values}
          change={(key, value) => set({ ...values, [key]: value })}
        />
        {error && <p role="alert">{error}</p>}
        <div className="actions end">
          <button type="button" className="secondary" onClick={close}>
            Cancel
          </button>
          <button disabled={busy}>{busy ? "Saving…" : "Save"}</button>
        </div>
      </form>
    </Modal>
  );
}

export function RowActions({ edit, remove }) {
  const [confirm, set] = useState(false);
  return (
    <div className="actions compact">
      {edit && (
        <button className="icon" aria-label="Edit" onClick={edit}>
          <Pencil />
        </button>
      )}
      <button
        aria-label="Delete"
        className="icon danger"
        onClick={() => set(true)}
      >
        <Trash2 />
      </button>
      {confirm && (
        <Modal title="Delete this record?" close={() => set(false)}>
          <p>
            This change is permanent. Linked accounts and loans must be kept
            until dependent entries are removed.
          </p>
          <div className="actions end">
            <button className="secondary" onClick={() => set(false)}>
              Cancel
            </button>
            <Action
              variant="red"
              run={async () => {
                await remove();
                set(false);
              }}
            >
              Confirm delete
            </Action>
          </div>
        </Modal>
      )}
    </div>
  );
}

export function Collection({
  user,
  slug,
  spec,
  refresh,
  reload,
  filter,
  children,
  onMonth,
}) {
  const [edit, set] = useState(null);
  const { data, error } = useData("/" + slug, refresh);
  const { title, noun, columns, fields, render } = spec;
  const plans = slug === "goals" || slug === "budgets";
  const items = data?.filter(filter || (() => true));
  function actions(item) {
    return (
      !user.demo && (
        <RowActions
          edit={() => set(item)}
          remove={async () => {
            await api.delete("/" + slug + "/" + item.id);
            reload();
          }}
        />
      )
    );
  }
  async function save(form) {
    const values = { ...form };
    if (values.month) {
      onMonth(values.month);
      values.month += "-01";
    }
    if (values.account_id === "") values.account_id = null;
    if (edit.id) await api.put("/" + slug + "/" + edit.id, values);
    else await api.post("/" + slug, values);
    reload();
  }
  return (
    <section className="panel collection">
      <div className="line">
        <h2>{title}</h2>
        <div className="actions">
          {children}
          {!user.demo && (
            <button onClick={() => set({})}>
              <Plus />
              Add {noun}
            </button>
          )}
        </div>
      </div>
      {!data ? (
        <Loading error={error} />
      ) : plans ? (
        items.length ? (
          <PlanCards
            items={items}
            goals={slug === "goals"}
            warnings={user.budget_warnings}
            actions={actions}
          />
        ) : (
          <Empty>
            {slug === "goals"
              ? "Set a target to see how much to save each month."
              : "Add a spending limit for this month to start tracking."}
          </Empty>
        )
      ) : (
        <Table
          labels={[...columns, ...(user.demo ? [] : ["Actions"])]}
          rows={items.map((item) => [
            ...render(item),
            ...(user.demo ? [] : [actions(item)]),
          ])}
          empty={"No " + title.toLowerCase() + " yet."}
        />
      )}
      {edit && (
        <Editor
          title={(edit.id ? "Edit " : "Add ") + noun}
          fields={fields}
          item={edit.month ? { ...edit, month: edit.month.slice(0, 7) } : edit}
          close={() => set(null)}
          save={save}
        />
      )}
    </section>
  );
}
