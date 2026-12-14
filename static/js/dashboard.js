/* Dashboard Deteksi Sampah — logika unggah, deteksi, informasi deteksi, dan grafik */
(function () {
  "use strict";

  var cfg = window.APP_CONFIG;
  var $ = function (id) { return document.getElementById(id); };

  var CLASS_COLORS = {
    Glass: "#2a9d8f", Metal: "#6b7a8f", Net: "#1b6ca8", PET_Bottle: "#3b82f6",
    Plastic_Buoy: "#f28c28", Plastic_Buoy_China: "#d62839", Plastic_ETC: "#8e5bd0",
    Rope: "#38b764", Styrofoam_Box: "#8ac926", Styrofoam_Buoy: "#ff8fab", Styrofoam_Piece: "#8b5cf6"
  };
  var ALLOWED_TYPES = ["image/jpeg", "image/png"];

  var state = { file: null, previewUrl: null, hasRun: false, busy: false, timer: null, chart: null };

  var el = {
    dropzone: $("dropzone"), input: $("fileInput"), main: $("dropzoneMain"), sub: $("dropzoneSub"),
    range: $("confRange"), confValue: $("confValue"), btn: $("detectBtn"),
    original: $("originalFrame"), result: $("resultFrame"), loading: $("loading"),
    badge: $("countBadge"), summary: $("resultSummary"), tbody: $("detailBody"),
    legend: $("distLegend"), alert: $("systemAlert"),
    infoTotalObj: $("infoTotalObj"), infoClassList: $("infoClassList"), infoAvgConf: $("infoAvgConf")
  };

  /* ---------------- Utilitas ---------------- */
  function toast(message, kind) {
    var wrap = document.createElement("div");
    wrap.className = "toast align-items-center text-bg-" + (kind || "danger") + " border-0";
    wrap.setAttribute("role", "alert");
    var inner = document.createElement("div");
    inner.className = "d-flex";
    var body = document.createElement("div");
    body.className = "toast-body";
    body.textContent = message;
    var close = document.createElement("button");
    close.type = "button";
    close.className = "btn-close btn-close-white me-2 m-auto";
    close.setAttribute("data-bs-dismiss", "toast");
    inner.appendChild(body); inner.appendChild(close); wrap.appendChild(inner);
    $("toastZone").appendChild(wrap);
    var t = new bootstrap.Toast(wrap, { delay: 6000 });
    wrap.addEventListener("hidden.bs.toast", function () { wrap.remove(); });
    t.show();
  }

  function colorFor(name, i) {
    return CLASS_COLORS[name] || "hsl(" + ((i * 47) % 360) + ",55%,50%)";
  }

  function setImage(frame, src, alt) {
    var old = frame.querySelector("img");
    if (old) old.remove();
    var empty = frame.querySelector(".img-empty");
    if (empty) empty.classList.add("d-none");
    var img = document.createElement("img");
    img.src = src; img.alt = alt;
    frame.insertBefore(img, frame.firstChild);
  }

  /* ---------------- Pemilihan file ---------------- */
  function chooseFile(file) {
    if (!file) return;
    if (ALLOWED_TYPES.indexOf(file.type) === -1) {
      toast("Format tidak didukung. Gunakan JPG, JPEG, atau PNG.");
      return;
    }
    if (file.size > cfg.maxUploadBytes) {
      toast("Ukuran file melebihi " + (cfg.maxUploadBytes / 1048576) + " MB.");
      return;
    }
    state.file = file;
    if (state.previewUrl) URL.revokeObjectURL(state.previewUrl);
    state.previewUrl = URL.createObjectURL(file);
    setImage(el.original, state.previewUrl, "Gambar asli");
    el.dropzone.classList.add("has-file");
    el.main.textContent = file.name;
    var sizeText = file.size >= 1048576
      ? (file.size / 1048576).toFixed(2) + " MB"
      : Math.max(1, Math.round(file.size / 1024)) + " KB";
    el.sub.textContent = sizeText + " · klik untuk mengganti";
    el.btn.disabled = false;
    state.hasRun = false;
  }

  el.input.addEventListener("change", function () { chooseFile(el.input.files[0]); });
  ["dragenter", "dragover"].forEach(function (ev) {
    el.dropzone.addEventListener(ev, function (e) { e.preventDefault(); el.dropzone.classList.add("drag"); });
  });
  ["dragleave", "drop"].forEach(function (ev) {
    el.dropzone.addEventListener(ev, function (e) { e.preventDefault(); el.dropzone.classList.remove("drag"); });
  });
  el.dropzone.addEventListener("drop", function (e) { chooseFile(e.dataTransfer.files[0]); });
  el.dropzone.addEventListener("keydown", function (e) {
    if (e.key === "Enter" || e.key === " ") { e.preventDefault(); el.input.click(); }
  });

  /* ---------------- Confidence threshold ---------------- */
  function currentConf() { return parseFloat(el.range.value); }
  el.range.addEventListener("input", function () { el.confValue.textContent = currentConf().toFixed(2); });
  el.range.addEventListener("change", function () {
    if (state.file && state.hasRun) {
      clearTimeout(state.timer);
      state.timer = setTimeout(runDetection, 250);
    }
  });

  /* ---------------- Deteksi ---------------- */
  function setBusy(busy) {
    state.busy = busy;
    el.loading.classList.toggle("d-none", !busy);
    el.btn.disabled = busy || !state.file;
    el.btn.innerHTML = busy
      ? '<span class="spinner-border spinner-border-sm me-2"></span>Mendeteksi…'
      : '<i class="bi bi-play-fill"></i> Mulai Deteksi';
  }

  function runDetection() {
    if (!state.file || state.busy) return;
    var conf = currentConf();
    var form = new FormData();
    form.append("image", state.file);
    form.append("conf", conf.toFixed(2));
    setBusy(true);

    fetch(cfg.apiDetect, { method: "POST", body: form })
      .then(function (res) {
        return res.json().catch(function () { return { ok: false, error: "Respons server tidak valid." }; })
          .then(function (data) { data.status = res.status; return data; });
      })
      .then(function (data) {
        if (!data.ok) throw new Error(data.error || "Deteksi gagal.");
        state.hasRun = true;
        renderResult(data);
      })
      .catch(function (err) {
        toast(err.message === "Failed to fetch" ? "Tidak dapat terhubung ke server." : err.message);
      })
      .finally(function () { setBusy(false); });
  }
  el.btn.addEventListener("click", runDetection);

  /* ---------------- Render hasil ---------------- */
  function renderResult(data) {
    setImage(el.result, data.result_url, "Hasil deteksi");
    el.badge.textContent = data.total + " objek";
    el.badge.classList.remove("d-none");

    el.summary.textContent = data.total === 0
      ? "Tidak ada objek dengan confidence ≥ " + data.conf.toFixed(2) + ". Coba turunkan threshold."
      : "Terdeteksi " + data.total + " objek pada confidence ≥ " + data.conf.toFixed(2) +
        " · waktu inferensi " + data.inference_ms + " ms · ukuran gambar " + data.image_size[0] + "×" + data.image_size[1] + " px";

    renderInfoCard(data);
    renderTable(data.detections);
    renderDistribution(data.distribution, data.total);
  }

  function renderInfoCard(data) {
    el.infoTotalObj.textContent = data.total;
    el.infoClassList.textContent = "";

    if (!data.distribution || data.distribution.length === 0) {
      var emptyLi = document.createElement("li");
      emptyLi.className = "detect-info-empty";
      emptyLi.textContent = "Tidak ada objek terdeteksi";
      el.infoClassList.appendChild(emptyLi);
      el.infoAvgConf.textContent = "0%";
      return;
    }

    data.distribution.forEach(function (d, i) {
      var li = document.createElement("li");
      var dot = document.createElement("span");
      dot.className = "dot";
      dot.style.background = colorFor(d.class_name, i);

      var nameSpan = document.createElement("span");
      nameSpan.className = "cls-name";
      nameSpan.textContent = d.class_name;

      var countSpan = document.createElement("span");
      countSpan.className = "cls-count";
      countSpan.textContent = ": " + d.count;

      li.appendChild(dot);
      li.appendChild(nameSpan);
      li.appendChild(countSpan);
      el.infoClassList.appendChild(li);
    });

    if (data.detections && data.detections.length > 0) {
      var sumConf = 0;
      data.detections.forEach(function (det) { sumConf += det.confidence; });
      var avg = (sumConf / data.detections.length) * 100;
      el.infoAvgConf.textContent = avg.toFixed(1) + "%";
    } else {
      el.infoAvgConf.textContent = "0%";
    }
  }

  function renderTable(rows) {
    el.tbody.textContent = "";
    if (!rows.length) {
      var tr = document.createElement("tr");
      var td = document.createElement("td");
      td.colSpan = 2;
      td.className = "text-center text-muted py-4";
      td.textContent = "Tidak ada objek terdeteksi.";
      tr.appendChild(td);
      el.tbody.appendChild(tr);
      return;
    }
    rows.forEach(function (d) {
      var tr = document.createElement("tr");

      // Kolom 1: Kelas
      var tdClass = document.createElement("td");
      var dot = document.createElement("span");
      dot.className = "dot d-inline-block me-2 rounded-circle";
      dot.style.cssText = "width:9px;height:9px;background:" + colorFor(d.class_name, d.class_id);
      tdClass.appendChild(dot);
      tdClass.appendChild(document.createTextNode(d.class_name));

      // Kolom 2: Confidence (format 2 desimal seperti 0.93)
      var tdConf = document.createElement("td");
      tdConf.className = "text-center fw-semibold";
      tdConf.textContent = d.confidence.toFixed(2);

      tr.appendChild(tdClass);
      tr.appendChild(tdConf);
      el.tbody.appendChild(tr);
    });
  }

  /* ---------------- Doughnut chart ---------------- */
  var centerText = {
    id: "centerText",
    afterDraw: function (chart) {
      var area = chart.chartArea, ctx = chart.ctx;
      var cx = (area.left + area.right) / 2, cy = (area.top + area.bottom) / 2;
      var ink = getComputedStyle(document.body).color;
      ctx.save();
      ctx.textAlign = "center"; ctx.textBaseline = "middle"; ctx.fillStyle = ink;
      ctx.font = "600 12px 'Segoe UI', system-ui, sans-serif";
      ctx.fillText("Total", cx, cy - 12);
      ctx.font = "700 26px 'Segoe UI', system-ui, sans-serif";
      ctx.fillText(String(chart.options.plugins.centerTotal || 0), cx, cy + 10);
      ctx.restore();
    }
  };

  function ensureChart() {
    if (state.chart) return state.chart;
    state.chart = new Chart($("distChart"), {
      type: "doughnut",
      data: { labels: ["Belum ada deteksi"], datasets: [{ data: [1], backgroundColor: ["#dbe7e1"], borderWidth: 2, borderColor: "#fff" }] },
      options: {
        cutout: "62%", responsive: true, maintainAspectRatio: false, animation: { duration: 350 },
        plugins: {
          legend: { display: false }, centerTotal: 0,
          tooltip: { callbacks: { label: function (c) { return state.chart.options.plugins.centerTotal ? " " + c.label + ": " + c.parsed + " objek" : " Belum ada deteksi"; } } }
        }
      },
      plugins: [centerText]
    });
    return state.chart;
  }

  function renderDistribution(dist, total) {
    var chart = ensureChart();
    el.legend.textContent = "";
    if (!dist.length) {
      chart.data.labels = ["Belum ada deteksi"];
      chart.data.datasets[0].data = [1];
      chart.data.datasets[0].backgroundColor = ["#dbe7e1"];
      chart.options.plugins.centerTotal = 0;
      var li = document.createElement("li");
      li.className = "text-muted"; li.textContent = "Tidak ada objek terdeteksi";
      el.legend.appendChild(li);
    } else {
      var colors = dist.map(function (d, i) { return colorFor(d.class_name, i); });
      chart.data.labels = dist.map(function (d) { return d.class_name; });
      chart.data.datasets[0].data = dist.map(function (d) { return d.count; });
      chart.data.datasets[0].backgroundColor = colors;
      chart.options.plugins.centerTotal = total;
      dist.forEach(function (d, i) {
        var item = document.createElement("li");
        var dot = document.createElement("span"); dot.className = "dot"; dot.style.background = colors[i];
        var name = document.createElement("span"); name.textContent = d.class_name;
        var cnt = document.createElement("span"); cnt.className = "cnt"; cnt.textContent = d.count;
        item.appendChild(dot); item.appendChild(name); item.appendChild(cnt);
        el.legend.appendChild(item);
      });
    }
    chart.update();
  }

  /* ---------------- Status sistem ---------------- */
  function loadHealth() {
    fetch(cfg.apiHealth).then(function (r) { return r.json(); }).then(function (h) {
      var msgs = [];
      if (!h.model_ready) msgs.push(h.model_message);
      if (!h.metrics_ready) msgs.push(h.metrics_message);
      if (msgs.length) {
        el.alert.textContent = msgs.join("  ");
        el.alert.classList.remove("d-none");
      }
    }).catch(function () {});
  }

  /* ---------------- Inisialisasi ---------------- */
  ensureChart();
  loadHealth();
})();