# Integração local — deformação por eixo (base v0.18.11)

## Estado e fronteira

Implementação experimental isolada em `/home/daytona/workspace/ta-axis-deform-work`, baseada no v0.18.11. A origem `/tmp/ta-integration-v019` não foi modificada e nada foi publicado. O recurso é uma propriedade-chave manual; não adiciona uma simulação automática de gravidade ou uma predefinição física de squash/stretch.

## Modelo e compatibilidade

- Permanecem `scale` (escala uniforme original) e o formato de projeto `traceanimator`, versão 1.
- Cada quadro novo contém `scaleX` e `scaleY`, percentuais multiplicadores independentes com intervalo seguro de 10–300%; 100% é neutro. A escala SVG efetiva é `scale * scaleX / 10000` no eixo X e `scale * scaleY / 10000` no eixo Y. Ex.: escala 100%, X 130%, Y 75% → `scale(1.3 0.75)`.
- Projeto v1 legado sem esses campos importa com ambos em 100%; salvar novamente grava os valores normalizados. Campos presentes fora do intervalo ou não numéricos são recusados pelo validador do projeto.
- Os eixos usam a interpolação/easing já existente. Playback, edição por propriedades, histórico, gravação de gestos, pivô, MUPI, persistência e SVG SMIL usam o mesmo modelo; a exportação não altera o JSON do projeto.

## Integração na árvore principal

1. Faça uma revisão do patch local antes de integrar; não copie a pasta inteira nem a pasta `dist` sobre a árvore alvo. A implementação altera `index.html`, `README.md`, `src/editor-01.js`–`src/editor-06.js` (exceto não houve mudança lógica em todos; use o patch real), `src/gesture-recording.js`, `src/layout.js`, `src/mupi.js`, `src/objects-model.js`, `src/sliders.js` e adiciona `tests/test_axis_deformation.py` e este documento. Consulte o diff para a lista exata de hunks; arquivos e módulos em desenvolvimento paralelo devem ser integrados seletivamente.
2. Aplique/rebaseie apenas os hunks de deformação à base atual. Preserve a versão visual `v0.18.11` mais a etiqueta experimental local até que uma versão formal seja definida. Não replique alterações da pessoa que trabalha em gravidade/UI sem coordenação.
3. Confirme a ordem de scripts em `index.html` e a lista usada por `build_offline.py`; os módulos alterados devem seguir a ordem existente (especialmente `editor-01` antes de módulos que usam `normalizeFrame`).
4. Rode os testes abaixo, verifique projetos v1 reais de cópia e exportações em pelo menos um navegador-alvo antes de promover. Só então produza o build oficial por meio do fluxo de integração do projeto.

## Testes

Na cópia desta entrega, com Python, pytest, Playwright e Chromium disponíveis:

```sh
for f in src/editor-01.js src/editor-02.js src/editor-03.js src/editor-04.js src/editor-05.js src/editor-06.js src/sliders.js src/layout.js src/gesture-recording.js src/mupi.js; do node --check "$f" || exit 1; done
python3 -m pytest -q tests/test_axis_deformation.py tests/test_project.py
python3 build_offline.py --output dist/TraceAnimator-v0.18.11-axis-experimental.html
```

O teste novo cobre ajuste X/Y, interpolação em tempo intermediário, salvamento e reabertura v1 legado sem `scaleX/scaleY`, geração SMIL do SVG e offset MUPI para eixo. `test_project.py` cobre persistência/validação já existente.

## Uso e limites para integração

1. Carregue a bola SVG de teste ou uma cópia do desenho.
2. Selecione a forma; ajuste **Deformação horizontal (%)** e **Deformação vertical (%)** por slider (digitação segue opcional); toque em **Adicionar quadro** no tempo desejado.
3. Crie outro quadro e ajuste os eixos para observar squash/stretch interpolado. 100% em ambos mantém o resultado da escala uniforme antiga.
4. Use **Salvar projeto** para manter os quadros editáveis e **Exportar SVG animado** para produzir SVG SMIL reproduzível em navegadores compatíveis.

Limitações deliberadas: deformação não é amarrada automaticamente à velocidade/impacto/gravidade; é preciso animar os eixos com keyframes. Escalas zero, negativas, cisalhamento, deformação livre e rigging não são suportados. O valor uniforme continua independente e multiplica os eixos. Alguns SVGs complexos já conhecidos pelo protótipo podem ser simplificados na importação; exportação SMIL varia conforme visualizador. Faça teste em cópias.
