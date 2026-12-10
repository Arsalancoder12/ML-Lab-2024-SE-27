const $ = (id) => document.getElementById(id);
const fmtLakh = (n) => n.toLocaleString("en-PK", { maximumFractionDigits: 2 });
const fmtPKR = (n) => n.toLocaleString("en-PK");

function showError(msg) {
  const el = $("error");
  el.textContent = msg;
  el.hidden = !msg;
}

async function loadOptions() {
  try {
    const res = await fetch("options");
    if (!res.ok) throw new Error();
    const o = await res.json();
    $("model").innerHTML = '<option value="">Select a model…</option>' +
      o.models.map((m) => `<option>${m}</option>`).join("");
    $("fuel").innerHTML = o.fuels.map((f) => `<option>${f}</option>`).join("");
    $("year").min = o.year.min; $("year").max = o.year.max; $("year").value = 2015;
    $("yearHint").textContent = `${o.year.min}–${o.year.max} supported`;
    $("kmHint").textContent = `${fmtPKR(o.km.min)}–${fmtPKR(o.km.max)} km supported`;
    $("foot").textContent =
      `Typical error on unseen cars: about ±${o.metrics.test_mae_lakh} lakh (R² ${o.metrics.test_r2}). ` +
      `Estimates ignore condition, city and seller.`;
  } catch {
    showError("Could not reach the price service. Please refresh and try again.");
  }
}

$("form").addEventListener("submit", async (e) => {
  e.preventDefault();
  showError(""); $("result").hidden = true;

  const body = {
    model: $("model").value,
    year: parseInt($("year").value, 10),
    km: parseFloat($("km").value),
    fuel: $("fuel").value,
  };
  if (!body.model) return showError("Please choose a car model.");
  if (!Number.isInteger(body.year)) return showError("Please enter the model year.");
  if (!(body.km > 0)) return showError("Please enter the mileage in km.");

  const btn = $("go");
  btn.disabled = true; btn.textContent = "Estimating…";
  try {
    const res = await fetch("predict", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    const data = await res.json();
    if (!res.ok) {
      const d = data.detail;
      const msg = Array.isArray(d)
        ? d.map((x) => (typeof x === "string" ? x : `${(x.loc || []).slice(-1)[0]}: ${x.msg}`)).join(" · ")
        : d || "Something went wrong.";
      return showError(msg);
    }
    $("price").textContent = `Rs ${fmtPKR(data.estimate_pkr)}`;
    $("range").textContent =
      `${fmtLakh(data.estimate_lakh)} lakh · likely between ${fmtLakh(data.range_lakh[0])} and ${fmtLakh(data.range_lakh[1])} lakh`;
    $("warnings").innerHTML = data.warnings.map((w) => `<li></li>`).join("");
    [...$("warnings").children].forEach((li, i) => (li.textContent = data.warnings[i]));
    $("result").hidden = false;
  } catch {
    showError("Could not reach the price service. Please try again.");
  } finally {
    btn.disabled = false; btn.textContent = "Estimate price";
  }
});

loadOptions();
