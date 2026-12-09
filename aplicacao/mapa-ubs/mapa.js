const porId = (id) => document.getElementById(id);
const unidades = porId("unidade");
const pontos = porId("pontos");
const detalhes = porId("detalhes");
const estado = porId("estado");
const vocab = "https://example.org/iot/";
const atributo = (entidade, chave) => entidade[vocab + chave] ?? entidade[chave];
const valor = (entidade, chave) => atributo(entidade, chave)?.value;
const numerico = (valor) => Number.isFinite(valor);
const localizar = (ubs) => {
  const ponto = valor(ubs, "location");
  if (ponto?.type !== "Point" || !Array.isArray(ponto.coordinates)) return null;
  const [lon, lat] = ponto.coordinates;
  return numerico(lon) && numerico(lat) && Math.abs(lon) <= 180 && Math.abs(lat) <= 90
    ? { lon, lat } : null;
};
const formatar = (n) => n.toLocaleString("pt-BR", { maximumFractionDigits: 6 });
let dados;
let zoom = 1;
let credencial = "";
const acesso = porId("acesso");

function texto(pai, tag, conteudo) {
  const elemento = document.createElement(tag);
  elemento.textContent = conteudo;
  pai.append(elemento);
  return elemento;
}

function relatorio(titulo, registros, vazio, renderizar) {
  texto(detalhes, "h3", titulo);
  if (!registros.length) {
    texto(detalhes, "p", vazio);
    return;
  }
  const lista = document.createElement("ul");
  detalhes.append(lista);
  registros.forEach((registro) => renderizar(lista.appendChild(document.createElement("li")), registro));
}

let mapaRuas;
let camadaRuas;
let marcadoresRuas;
let selecaoAnterior;
let tilesCarregados = 0;
let errosTiles = 0;

function enquadrarUnidades() {
  const locais = dados.UBS.filter(ubs => ubs.local).map(ubs => [ubs.local.lat, ubs.local.lon]);
  if (locais.length) mapaRuas.fitBounds(locais, { padding: [35, 35], maxZoom: 14 });
}

function desenharRuas(selecionada) {
  porId("mapa").hidden = true;
  porId("mapa-ruas").hidden = false;
  if (!mapaRuas) {
    mapaRuas = L.map("mapa-ruas", { zoomControl: false, minZoom: 9, maxZoom: 18 }).setView([-5.81, -35.22], 12);
    camadaRuas = L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
      maxZoom: 18,
      attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
    }).addTo(mapaRuas);
    camadaRuas.on("tileload", () => { tilesCarregados++; });
    camadaRuas.on("tileerror", () => {
      errosTiles++;
      if (!tilesCarregados && errosTiles >= 3) {
        porId("base-mapa").value = "grade";
        mostrar();
        porId("legenda").textContent = "Base de ruas indisponível. Grade offline ativa; coordenadas e dados das UBS permanecem disponíveis.";
      }
    });
    marcadoresRuas = L.layerGroup().addTo(mapaRuas);
    mapaRuas.on("zoomend", () => {
      porId("ampliar").disabled = mapaRuas.getZoom() >= 18;
      porId("reduzir").disabled = mapaRuas.getZoom() <= 9;
    });
  }
  marcadoresRuas.clearLayers();
  dados.UBS.forEach((ubs, index) => {
    if (!ubs.local) return;
    const icone = L.divIcon({
      className: "marcador-ubs" + (ubs === selecionada ? " marcador-selecionado" : ""),
      html: `<span>${index + 1}</span>`, iconSize: [34, 34], iconAnchor: [17, 17],
    });
    L.marker([ubs.local.lat, ubs.local.lon], {icon: icone, title: ubs.nome, alt: ubs.nome, keyboard: true})
      .addTo(marcadoresRuas).on("click", () => { unidades.value = ubs.id; mostrar(); });
  });
  mapaRuas.invalidateSize();
  if (!selecaoAnterior) enquadrarUnidades();
  else if (selecaoAnterior !== selecionada.id && selecionada.local) {
    mapaRuas.setView([selecionada.local.lat, selecionada.local.lon], Math.max(14, mapaRuas.getZoom()));
  }
  selecaoAnterior = selecionada.id;
  porId("ampliar").disabled = mapaRuas.getZoom() >= 18;
  porId("reduzir").disabled = mapaRuas.getZoom() <= 9;
  porId("enquadrar").disabled = false;
  porId("legenda").textContent = "Ruas e bairros de Natal · Arraste para navegar. Localizações: portal da Prefeitura · Estoques e temperaturas simulados.";
}

function desenharMapa(selecionada) {
  if (porId("base-mapa").value === "ruas" && window.L) {
    desenharRuas(selecionada);
    return;
  }
  porId("mapa-ruas").hidden = true;
  porId("mapa").hidden = false;

  const localizadas = dados.UBS.filter((ubs) => ubs.local);
  porId("ampliar").disabled = !selecionada.local || zoom === 8;
  porId("reduzir").disabled = zoom === 1;
  porId("enquadrar").disabled = zoom === 1;
  porId("legenda").textContent = localizadas.length
    ? "Grade de latitude e longitude · Norte para cima"
    : "Nenhuma UBS com coordenadas disponíveis.";
  if (!localizadas.length) return;
  const lons = localizadas.map(({ local }) => local.lon);
  const lats = localizadas.map(({ local }) => local.lat);
  const largura = Math.max(Math.max(...lons) - Math.min(...lons), 0.005) / 0.80 / zoom;
  const altura = Math.max(Math.max(...lats) - Math.min(...lats), 0.005) / 0.80 / zoom;
  const centro = zoom > 1 && selecionada.local ? selecionada.local : {
    lon: (Math.max(...lons) + Math.min(...lons)) / 2,
    lat: (Math.max(...lats) + Math.min(...lats)) / 2,
  };
  localizadas.forEach((ubs) => {
    const x = 50 + (ubs.local.lon - centro.lon) / largura * 100;
    const y = 50 - (ubs.local.lat - centro.lat) / altura * 100;
    ubs.marcador.hidden = x < 4 || x > 96 || y < 4 || y > 96;
    ubs.marcador.style.left = x + "%";
    ubs.marcador.style.top = y + "%";
    ubs.marcador.setAttribute("aria-pressed", String(ubs === selecionada));
  });
}

function mostrar() {
  const ubs = dados.UBS.find(({ id }) => id === unidades.value);
  if (!ubs.local) zoom = 1;
  desenharMapa(ubs);
  detalhes.replaceChildren();
  texto(detalhes, "h2", ubs.nome);
  texto(detalhes, "p", ubs.local
    ? `Latitude ${formatar(ubs.local.lat)}° · Longitude ${formatar(ubs.local.lon)}°`
    : "Coordenadas indisponíveis.");
  const vinculados = (tipo) => dados[tipo].filter((entidade) => atributo(entidade, "ubs")?.object === ubs.id);
  relatorio("Estoque de vacinas", vinculados("VaccineStock"), "Sem registros de estoque.", (item, estoque) => {
    const qtd = valor(estoque, "quantidadeDisponivel");
    texto(item, "strong", valor(estoque, "vacina") ?? "Vacina sem nome");
    texto(item, "span", numerico(qtd) ? `${formatar(qtd)} doses` : "Quantidade indisponível");
  });
  relatorio("Estado térmico", vinculados("Refrigerador"), "Sem refrigerador cadastrado.", (item, ref) => {
    const temperatura = valor(ref, "temperature");
    const leitura = numerico(temperatura) ? `${formatar(temperatura)} °C` : "Temperatura indisponível";
    const situacao = !numerico(temperatura) ? "Faixa não avaliada"
      : temperatura >= 2 && temperatura <= 8 ? "Na faixa de 2 a 8 °C" : "Fora da faixa de 2 a 8 °C";
    texto(item, "strong", valor(ref, "sensor") ?? ref.id);
    texto(item, "span", `${leitura} · ${situacao}`);
    const observada = atributo(ref, "temperature")?.observedAt;
    const data = new Date(observada);
    if (observada && !Number.isNaN(data.getTime())) {
      texto(item, "span", "Observada em " + data.toLocaleString("pt-BR", { timeZone: "America/Fortaleza" }) + " (Fortaleza)");
    }
  });
}

async function carregar() {
  const atualizar = porId("atualizar");
  atualizar.disabled = true;
  porId("entrar").disabled = true;
  estado.textContent = "Consultando o Orion-LD…";
  try {
    const resposta = await fetch("/api/mapa", {
      headers: { Authorization: "Bearer " + credencial },
    });
    if (resposta.status === 401) {
      credencial = "";
      acesso.hidden = false;
      atualizar.hidden = true;
      porId("painel").hidden = true;
      estado.textContent = "Token do mapa inválido.";
      porId("token").focus();
      return;
    }
    if (!resposta.ok) throw new Error("Consulta indisponível");
    dados = await resposta.json();
    acesso.hidden = true;
    atualizar.hidden = false;
    const anterior = unidades.value;
    unidades.replaceChildren();
    pontos.replaceChildren();
    dados.UBS.forEach((ubs) => {
      ubs.nome = valor(ubs, "nome") ?? ubs.id;
      ubs.local = localizar(ubs);
    });
    dados.UBS.sort((a, b) => a.nome.localeCompare(b.nome, "pt-BR"));
    dados.UBS.forEach((ubs, index) => {
      unidades.add(new Option(ubs.nome, ubs.id));
      if (!ubs.local) return;
      const marcador = texto(pontos, "button", index + 1);
      marcador.type = "button";
      marcador.className = "ponto";
      marcador.title = ubs.nome;
      marcador.setAttribute("aria-label", ubs.nome);
      marcador.onclick = () => { unidades.value = ubs.id; mostrar(); };
      ubs.marcador = marcador;
    });
    porId("painel").hidden = dados.UBS.length === 0;
    estado.textContent = dados.UBS.length
      ? `${dados.UBS.length} UBS · Fonte: Orion-LD · Selecione uma unidade no mapa ou na lista.`
      : "Nenhuma UBS encontrada no Orion-LD.";
    if (dados.UBS.length) {
      if (dados.UBS.some(({ id }) => id === anterior)) unidades.value = anterior;
      mostrar();
    }
  } catch {
    porId("painel").hidden = true;
    estado.textContent = "Não foi possível carregar os dados pelo gateway. Tente novamente.";
    atualizar.hidden = false;
  } finally {
    atualizar.disabled = false;
    porId("entrar").disabled = false;
  }
}

unidades.onchange = mostrar;
porId("ampliar").onclick = () => { if (porId("base-mapa").value === "ruas" && mapaRuas) mapaRuas.zoomIn(); else { zoom *= 2; mostrar(); } };
porId("reduzir").onclick = () => { if (porId("base-mapa").value === "ruas" && mapaRuas) mapaRuas.zoomOut(); else { zoom /= 2; mostrar(); } };
porId("enquadrar").onclick = () => { if (porId("base-mapa").value === "ruas" && mapaRuas) enquadrarUnidades(); else { zoom = 1; mostrar(); } };
porId("base-mapa").onchange = () => { selecaoAnterior = null; mostrar(); };
porId("atualizar").onclick = carregar;
acesso.onsubmit = (evento) => {
  evento.preventDefault();
  credencial = porId("token").value.trim();
  porId("token").value = "";
  carregar();
};
