function minutes(time) {
  const [h, m] = time.split(":").map(Number);
  return h * 60 + m;
}

function score(flight, date, deadline) {
  const hour = Math.floor(minutes(flight.dep) / 60);
  const buffer = minutes(deadline) - minutes(flight.arr);
  const keys = {
    origin: "DFW", destination: "DEN", carrier: flight.carrier,
    weekday: (new Date(date + "T00:00Z").getUTCDay() + 6) % 7,
    departure_hour: hour, arrival_hour: Math.floor(minutes(flight.arr) / 60),
    distance_band: 2, route: "DFW-DEN", carrier_departure: flight.carrier + "-" + hour,
    origin_departure: "DFW-" + hour
  };
  const effects = Object.entries(keys).map(([key, value]) =>
    [key, DATA.slope * (DATA.model.terms[key]?.[value] ?? 0)]);
  const logit = effects.reduce((sum, term) => sum + term[1],
    DATA.offset + DATA.slope * DATA.model.intercept);
  const p30 = 1 / (1 + Math.exp(-logit));

  function count(group) {
    let n = 0, hits = 0, before = 0;
    for (const [delay, frequency] of Object.entries(group)) {
      n += frequency;
      if (+delay <= 30) hits += frequency;
      if (+delay <= buffer) before += frequency;
    }
    return {n, hits, before};
  }
  let sample = count(DATA.groups[Math.floor(hour / 6)]);
  const pooled = Math.min(sample.hits, sample.n - sample.hits) < 30;
  if (pooled) sample = count(DATA.groups[4]);
  const {n, hits, before} = sample;
  const p = buffer <= 30 ? p30 * (before / hits)
    : p30 + (1 - p30) * ((before - hits) / (n - hits));
  return {p, p30, buffer, n, pooled, effects};
}

function rank(options, prefs) {
  return options.map((f, index) => {
    const result = score(f, prefs.day, prefs.by);
    const status = f.dep < prefs.early ? "Too early" : f.price > prefs.budget ?
      "Over budget" : result.p < prefs.minimum ? "Below minimum" : "";
    return {...f, ...result, index, status};
  }).sort((a,b) => Number(!!a.status) - Number(!!b.status) || a.price-b.price || b.p-a.p);
}
