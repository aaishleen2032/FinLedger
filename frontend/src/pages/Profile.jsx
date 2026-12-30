import { useState } from "react";
import { useDispatch } from "react-redux";
import { Camera, Trash2, ShieldCheck, SlidersHorizontal } from "lucide-react";
import { Avatar, Heading, Modal } from "../components/UI";
import api, { message } from "../services/api";
import { sessionReceived, notify } from "../store";

function Personal({ user, run, busy }) {
  const [handle, setHandle] = useState(user.username);
  const [photoError, setPhotoError] = useState("");
  const changed = handle.trim().toLowerCase() !== user.username;
  async function submit(event) {
    event.preventDefault();
    const body = Object.fromEntries(new FormData(event.currentTarget));
    if (await run(() => api.put("/auth/me", body), "Profile saved"))
      setHandle(body.username.trim().toLowerCase());
  }
  function upload(event) {
    const file = event.target.files[0];
    event.target.value = "";
    if (!file) return;
    if (
      file.size > 2 * 1024 * 1024 ||
      !["image/png", "image/jpeg", "image/webp"].includes(file.type)
    ) {
      setPhotoError("Choose a JPEG, PNG or WebP image up to 2 MB.");
      return;
    }
    setPhotoError("");
    run(
      () =>
        api.put("/auth/avatar", file, {
          headers: { "Content-Type": file.type },
        }),
      "Photo updated",
    );
  }
  return (
    <section className="panel">
      <div className="photoRow">
        <Avatar />
        <div>
          <h2>{user.name}</h2>
          <p>@{user.username}</p>
        </div>
      </div>
      {!user.demo && (
        <>
          <div className="actions">
            <label className="button secondary upload">
              <Camera />
              {user.avatar_version ? "Replace photo" : "Upload photo"}
              <input
                disabled={busy}
                type="file"
                accept="image/jpeg,image/png,image/webp"
                onChange={upload}
              />
            </label>
            {user.avatar_version && (
              <button
                disabled={busy}
                type="button"
                className="plain danger"
                onClick={() => {
                  setPhotoError("");
                  run(() => api.delete("/auth/avatar"), "Photo removed");
                }}
              >
                Remove photo
              </button>
            )}
          </div>
          <small>JPEG, PNG or WebP · up to 2 MB and 12 megapixels</small>
          {photoError && <p role="alert">{photoError}</p>}
        </>
      )}
      <form onSubmit={submit}>
        <fieldset disabled={busy || user.demo}>
          <div className="fields">
            <label>
              First name
              <input
                name="first_name"
                required
                maxLength="80"
                autoComplete="given-name"
                defaultValue={user.first_name}
              />
            </label>
            <label>
              Last name
              <input
                name="last_name"
                maxLength="80"
                autoComplete="family-name"
                defaultValue={user.last_name}
              />
            </label>
          </div>
          <label>
            Username
            <input
              name="username"
              value={handle}
              onChange={(e) => setHandle(e.target.value)}
              required
              minLength="3"
              maxLength="30"
              pattern="[a-zA-Z0-9_]+"
              title="3–30 letters, numbers or underscores"
            />
          </label>
          {changed && (
            <label>
              Confirm username change with your password
              <input
                type="password"
                name="current"
                required
                autoComplete="current-password"
              />
            </label>
          )}
          <label>
            Email address
            <input value={user.email} readOnly />
            <small>Email cannot be changed.</small>
          </label>
          <label>
            Biography
            <textarea
              name="bio"
              rows={3}
              defaultValue={user.bio}
              placeholder="What are you saving for?"
              maxLength={300}
            />
          </label>
          <button>Save profile</button>
        </fieldset>
      </form>
    </section>
  );
}
function Preferences({ user, run, busy }) {
  const [currency, choose] = useState(user.currency);
  function submit(event) {
    event.preventDefault();
    const fields = new FormData(event.currentTarget);
    const prefs = {
      appearance: fields.get("appearance"),
      dashboard_range: fields.get("dashboard_range"),
      currency,
      inr_per_unit: fields.get("rate") || 1,
      budget_warnings: fields.has("warnings"),
      notifications: fields.has("notifications"),
    };
    run(() => api.put("/auth/preferences", prefs), "Preferences saved");
  }
  return (
    <form className="panel" onSubmit={submit}>
      <h2>
        <SlidersHorizontal /> Preferences
      </h2>
      <fieldset disabled={busy || user.demo}>
        <div className="fields">
          <label>
            Appearance
            <select name="appearance" defaultValue={user.appearance}>
              <option value="system">System</option>
              <option value="light">Light</option>
              <option value="dark">Dark</option>
            </select>
          </label>
          <label>
            Dashboard range
            <select name="dashboard_range" defaultValue={user.dashboard_range}>
              <option>Month</option>
              <option>Quarter</option>
              <option>Year</option>
            </select>
          </label>
          <label>
            Dashboard currency
            <select value={currency} onChange={(e) => choose(e.target.value)}>
              {["INR", "USD", "EUR", "GBP"].map((code) => (
                <option key={code}>{code}</option>
              ))}
            </select>
          </label>
          {currency !== "INR" && (
            <label>
              INR per {currency}
              <input
                key={currency}
                type="number"
                name="rate"
                required
                min="0.0001"
                max="99999999.9999"
                step="0.0001"
                defaultValue={
                  user.currency === currency ? user.inr_per_unit : ""
                }
              />
            </label>
          )}
        </div>
        <small>Applies to the dashboard overview only.</small>
        <label className="switchLine">
          <input
            type="checkbox"
            name="warnings"
            defaultChecked={user.budget_warnings}
          />{" "}
          Highlight budgets at their warning threshold
        </label>
        <label className="switchLine">
          <input
            type="checkbox"
            name="notifications"
            defaultChecked={user.notifications}
          />{" "}
          Show in-app confirmations after changes
        </label>
        <button>Save preferences</button>
      </fieldset>
    </form>
  );
}
function Security({ user, run, busy }) {
  const [deleting, set] = useState(false),
    [error, fail] = useState(""),
    [waiting, wait] = useState(false);
  async function password(event) {
    event.preventDefault();
    const form = event.currentTarget,
      body = Object.fromEntries(new FormData(form));
    if (await run(() => api.put("/auth/password", body), "Password changed"))
      form.reset();
  }
  async function remove(event) {
    event.preventDefault();
    wait(true);
    try {
      await api.delete("/auth/me", {
        data: Object.fromEntries(new FormData(event.currentTarget)),
      });
      window.location.replace("/");
    } catch (e) {
      fail(message(e));
      wait(false);
    }
  }
  return (
    <section className="panel">
      <h2>
        <ShieldCheck /> Account security
      </h2>
      <form onSubmit={password}>
        <fieldset disabled={busy || user.demo}>
          <label>
            Current password
            <input
              name="current"
              type="password"
              required
              autoComplete="current-password"
            />
          </label>
          <label>
            New password
            <input
              name="password"
              type="password"
              minLength={12}
              required
              autoComplete="new-password"
            />
          </label>
          <small>At least 12 characters.</small>
          <button>Change password</button>
        </fieldset>
      </form>
      {!user.demo && (
        <button
          className="plain danger"
          disabled={busy}
          onClick={() => {
            fail("");
            set(true);
          }}
        >
          <Trash2 />
          Delete account
        </button>
      )}
      {deleting && (
        <Modal title="Permanently delete account?" close={() => set(false)}>
          <form onSubmit={remove}>
            <p>
              This permanently removes your profile, transactions, linked
              records and saved calculations. This cannot be undone.
            </p>
            <label>
              Type DELETE to confirm
              <input
                name="confirmation"
                autoComplete="off"
                pattern="DELETE"
                required
              />
            </label>
            <label>
              Confirm current password
              <input
                name="current"
                type="password"
                autoComplete="current-password"
                required
              />
            </label>
            {error && <p role="alert">{error}</p>}
            <div className="actions end">
              <button
                type="button"
                className="secondary"
                disabled={waiting}
                onClick={() => set(false)}
              >
                Cancel
              </button>
              <button className="red" disabled={waiting}>
                Permanently delete
              </button>
            </div>
          </form>
        </Modal>
      )}
    </section>
  );
}
export default function Profile({ user }) {
  const [busy, wait] = useState(false),
    [status, set] = useState(null);
  const dispatch = useDispatch();
  async function run(action, text) {
    wait(true);
    set(null);
    try {
      const { data } = await action();
      dispatch(sessionReceived(data));
      if (data.notifications) dispatch(notify(text));
      else set({ text });
      return true;
    } catch (e) {
      set({ error: true, text: message(e) });
      return false;
    } finally {
      wait(false);
    }
  }
  const props = { user, busy, run };
  return (
    <>
      <Heading
        title="My Profile"
        sub={
          user.demo
            ? "Demo profile · Read only"
            : "Personal details, preferences and security"
        }
      />
      {status && (
        <div className="feedback" role={status.error ? "alert" : "status"}>
          {status.text}
        </div>
      )}
      <div className="two settings">
        <Personal {...props} />
        <div>
          <Preferences {...props} />
          <Security {...props} />
        </div>
      </div>
    </>
  );
}
