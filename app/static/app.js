const form = document.querySelector("form");
const inputs = [...form.querySelectorAll("input")];
const price = document.querySelector("#price");
const rate = document.querySelector("#rate");
const money = n => "₹" + Math.round(n).toLocaleString("en-IN");
let pending, latest = 0;

function update() {
  const id = ++latest;
  clearTimeout(pending);
  const values = {};
  for (const input of inputs) {
    const n = input.valueAsNumber;
    values[input.id] = n;
    const unit = input.id === "age_years" && n === 1 ? " year" : input.dataset.unit;
    document.querySelector('output[for="' + input.id + '"]').value = n.toLocaleString("en-IN") + unit;
  }
  pending = setTimeout(async () => {
    try {
      const res = await fetch("/predict", {
        method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(values)
      });
      if (!res.ok) throw Error();
      const result = await res.json();
      if (id !== latest) return;
      price.textContent = money(result.price_inr);
      rate.textContent = money(result.price_inr / values.area_sqft) + " per sq ft";
    } catch {
      if (id !== latest) return;
      price.textContent = "Unavailable";
      rate.textContent = "Check the API and try again.";
    }
  }, 100);
}
form.addEventListener("input", update);
form.addEventListener("reset", () => setTimeout(update, 0));
update();

async function report() {
  const el = document.querySelector("#metrics");
  try {
    const res = await fetch("/metrics");
    if (!res.ok) throw Error();
    const m = await res.json();
    el.textContent = "We trained a linear regression model on " + m.train_rows.toLocaleString("en-IN")
      + " sales and tested it on " + m.test_rows + " other homes. Its average absolute error was "
      + money(m.mae_inr) + ". Always predicting the training set’s median price gave an average error of "
      + money(m.baseline_mae_inr) + ".";
  } catch {
    el.textContent = "Test results are unavailable.";
  }
}
report();
