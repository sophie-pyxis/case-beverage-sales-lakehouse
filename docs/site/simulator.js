// The simulator: what does a reader see while a broken batch is being loaded?
//
// What it does: applies the rules of the contract to a small batch and lists four moments of the load.
// Who calls it: the page, after each change; tests/test_docs.py compares `simulate` with the real pipeline.
// What it returns: `simulate` gives the verdict of the audit and the totals of both kinds of reader.
//
//   settings -> simulate() -> verdict + moments[4] -> the page shows one moment

// Every sale costs the same, so the reader can check the sums without a calculator.
const PRICE = 10;
// Yesterday's release, all in June.
const JUNE = 100;
// Today's file, all in July.
const NORTH = 100;
// The south is nine times larger, which is why it can hide the north.
const SOUTH = 900;
// The two limits of contracts/sales.yml: for the whole batch and for one region.
const LIMITS = { batch: 0.02, region: 0.1 };

// The whole model in one function without any access to the page, so a test can run it.
function simulate({ duplicates, missing, north, returns, late, crash }) {
  // Copies and late sales come from the south, so the north always has 100 rows.
  const rows = { north: NORTH, south: SOUTH + duplicates + late };
  // The missing amounts are all in one region.
  const refused = { north: north ? missing : 0, south: north ? 0 : missing };
  // Share of the whole batch.
  const share = missing / (rows.north + rows.south);
  // Share of the worst region.
  const worst = Math.max(refused.north / rows.north, refused.south / rows.south);
  // Which limit stops the release; the region is the one that people forget.
  const reasons = [share > LIMITS.batch && "batch", worst > LIMITS.region && "region"].filter(Boolean);
  // Late sales change a month that was already reported.
  const june = (JUNE + late) * PRICE;
  // A return counts twice: the sale is missing and its price is taken away.
  const july = (NORTH + SOUTH - missing - 2 * returns) * PRICE;
  // Yesterday's numbers; copies never appear in them or in the new ones.
  const old = { fact: JUNE * PRICE, summary: JUNE * PRICE, june: JUNE * PRICE };
  // The sales table is new and the summary is still old.
  const half = { ...old, fact: june + july };
  // Both tables are new.
  const full = { fact: june + july, summary: june + july, june };
  // A reader of the folders sees each write; after a crash nothing more is written.
  const direct = crash ? [old, half, half, half] : [old, half, full, full];
  // A release appears only when the load has finished and the audit agrees.
  const published = !crash && reasons.length === 0;
  // A reader of the release sees one change at most.
  const careful = [old, old, old, published ? full : old];
  // Everything that the page or the test needs.
  return { share, worst, reasons, published, direct, careful };
}

// Node has no page, so the rest runs only in a browser.
if (typeof document !== "undefined") {
  // A short name for the lookup that is used everywhere.
  const find = (id) => document.getElementById(id);
  // The page exists in two languages, and the script serves both.
  const language = document.documentElement.lang;
  // Both sentences stand side by side, so nobody updates only one.
  const say = (english, portuguese) => (language === "pt-BR" ? portuguese : english);
  // Two decimals and the separators of the language, as in a report.
  const money = (value) => value.toLocaleString(language, { minimumFractionDigits: 2 });
  // One decimal is enough to compare a share with its limit.
  const percent = (value) => value.toLocaleString(language, { style: "percent", minimumFractionDigits: 1 });
  // The four buttons, in the order of time.
  const buttons = [...find("moments").children];
  // The most surprising moment comes first.
  let moment = 1;

  // Chooses the one sentence that matters most at this moment.
  const explain = (result, careful, seen, crash) => {
    // Why the audit says no; the region is named first, because the total looks fine.
    const cause = result.reasons.includes("region")
      // The group limit was crossed, so the group is the news.
      ? say(`${percent(result.worst)} of the rows of one region were refused (limit 10%), although it is only ${percent(result.share)} of the batch.`,
        // The same sentence for the Portuguese page.
        `${percent(result.worst)} das linhas de uma região foram recusadas (limite de 10%), embora sejam só ${percent(result.share)} do lote.`)
      // Otherwise the whole batch is over its limit.
      : say(`${percent(result.share)} of the batch was refused (limit 2%).`, `${percent(result.share)} do lote foi recusado (limite de 2%).`);
    // Before the load both ways look the same.
    if (moment === 0) return [true, say("Yesterday's release. Both tables agree.", "A versão publicada ontem. As duas tabelas concordam.")];
    // Two totals for one question is the worst state, so it is reported before anything else.
    if (seen.fact !== seen.summary) {
      // After a crash nobody finishes the job.
      return [false, crash && moment > 1
        // Two moments pass and nothing gets better.
        ? say("The job died here. The two tables disagree until somebody repairs them.", "O job morreu aqui. As duas tabelas discordam até alguém consertar.")
        // In a normal load this state is short, and still visible.
        : say("Half a load is visible: two reports opened now would show different totals.", "Metade da carga está visível: dois relatórios abertos agora mostrariam totais diferentes.")];
    }
    // The audit speaks only at the last moment.
    if (moment === 3 && result.reasons.length > 0 && !crash) {
      // The same alarm, with two very different consequences.
      return careful
        // The careful reader keeps a complete number.
        ? [true, say(`The audit refused the load: ${cause} The report still shows yesterday's release, which is complete.`,
          // The same sentence for the Portuguese page.
          `A auditoria recusou a carga: ${cause} O relatório continua com a versão de ontem, que está completa.`)]
        // The direct reader has the damage already.
        : [false, say(`The alarm rings: ${cause} But the wrong total is already in the report.`,
          // The same sentence for the Portuguese page.
          `O alarme toca: ${cause} Mas o total errado já está no relatório.`)];
    }
    // A careful reader waits without noticing.
    if (careful && !(moment === 3 && result.published)) {
      // The new files exist, and the pointer has not moved.
      return [true, crash && moment > 1
        // The unfinished files belong to no release.
        ? say("The job died, and no reader noticed. Run it again; nothing needs repair.", "O job morreu e nenhum leitor percebeu. Basta rodar de novo; não há nada a consertar.")
        // Work in progress stays invisible.
        : say("New files are being written out of sight. The report still shows yesterday's release.", "Os arquivos novos são gravados fora da vista. O relatório continua com a versão de ontem.")];
    }
    // The direct reader sees a complete load that nobody has checked yet.
    if (moment === 2) return [false, say("The tables agree, but nobody has checked them yet.", "As tabelas concordam, mas ninguém as conferiu ainda.")];
    // Good news still has a consequence: a closed month may have changed.
    return [true, say("The checks passed and both tables agree.", "As verificações passaram e as duas tabelas concordam.")
      // The notice appears only when June is different.
      + (seen.june > JUNE * PRICE ? say(" June changed after it was reported; tell its readers.", " Junho mudou depois de publicado; avise quem usa esse número.") : "")];
  };

  // Reads the controls, runs the model and writes the answer.
  const update = () => {
    // The five numbers and switches of the form.
    const settings = { north: find("north").checked, crash: find("crash").checked };
    // Each slider also shows its value.
    for (const id of ["duplicates", "missing", "returns", "late"]) {
      // Sliders give text, the model needs numbers.
      settings[id] = Number(find(id).value);
      // The number stands beside its label.
      find(`${id}-value`).textContent = settings[id];
    }
    // The model knows nothing about the page.
    const result = simulate(settings);
    // Which of the two readers is watching.
    const careful = document.querySelector("input[name=flow]:checked").value === "careful";
    // What this reader sees at this moment.
    const seen = (careful ? result.careful : result.direct)[moment];
    // The three lines of the report.
    for (const name of ["fact", "summary", "june"]) find(`seen-${name}`).textContent = money(seen[name]);
    // Exactly one button is pressed.
    buttons.forEach((button, index) => button.setAttribute("aria-pressed", String(index === moment)));
    // A verdict and the reason for it.
    const [good, sentence] = explain(result, careful, seen, settings.crash);
    // Colour repeats what the sentence says.
    find("verdict").classList.toggle("bad", !good);
    // Screen readers announce the change.
    find("verdict").textContent = sentence;
  };

  // Each button is a moment.
  buttons.forEach((button, index) => button.addEventListener("click", () => {
    // Remember where the reader is.
    moment = index;
    // Show that moment.
    update();
  }));
  // One listener serves sliders, switches and choices.
  find("lab").addEventListener("input", update);
  // The first answer appears before any click.
  update();
}
