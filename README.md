# TraceAnimator

Protótipo de editor de animação vetorial que abre SVGs, permite criar quadros-chave e exportar SVG animado. Inclui mouse touch e movimento do palco.

## Abrir a versão em arquivos separados

Baixe a pasta preservando a estrutura e abra `index.html` em um navegador compatível. A execução não precisa de servidor nem de pacotes; alguns navegadores podem restringir arquivos locais.

## Exemplo animado

O exemplo inicial usa o personagem original enviado por Arlindo, com formas individuais e quadros editáveis. Toque em **Reproduzir** para ver a dança de quatro segundos. Selecione uma forma para ver e alterar seus quadros; **Salvar projeto** preserva as trilhas, e **Exportar SVG animado** cria uma animação reproduzível em navegadores compatíveis. O desenho original está em `personagem-original.svg`.

## Mouse touch em tela inteira

Em uma tela em pé, o editor é compacto para manter palco, linha do tempo e propriedades visíveis. Ative **Mouse touch** e deslize em qualquer área do editor para mover o ponteiro. Os botões flutuantes L, M e R fazem os cliques; use a faixa superior do painel para mudá-lo de lugar. As setas ao lado dos quadros percorrem a lista. Desligue o mouse touch para voltar ao toque normal.

## Gerar um único HTML offline

Com Python 3, execute `python3 build_offline.py`. O arquivo gerado é `dist/TraceAnimator.html`; para gerar a versão distribuível v0.18.6, use `python3 build_offline.py --output dist/TraceAnimator-v0.18.6.html`. A montagem usa somente a biblioteca padrão do Python e incorpora os estilos e scripts locais no HTML.

## Estrutura

- `index.html`: interface e ordem de carregamento.
- `src/editor-01.js` a `src/editor-06.js`: lógica do editor, animação, quadros e projetos; carregados nessa ordem.
- `src/mouse-touch.js`: ponteiro virtual e botões.
- `src/palco.js`: movimentação e centralização da visualização.
- `src/layout.js` e `src/multitrack.js`: organização do espaço de trabalho e faixas da linha do tempo.
- `src/objects-model.js` e `src/objects-ui.js`: organização e interface do painel Objetos.
- `src/sliders.js`, `src/pivot-loupe.js` e `src/gesture-recording.js`: controles de propriedades, pivô e gravação de gestos.
- `styles/`: estilos separados por componente.
- `build_offline.py`: montagem do HTML único.
- `tests/`: testes opcionais, incluindo testes de interface com Playwright e Chromium.

Para os testes, instale Python, pytest e Playwright e disponibilize Chromium. Execute a suíte com `python3 -m pytest -q` ou selecione um arquivo, por exemplo `python3 -m pytest -q tests/test_project.py`. A disponibilidade do navegador pode variar conforme o sistema.

## Limitações

É um protótipo, ainda sem ferramenta caneta. Alguns SVGs complexos podem ser alterados na importação; scripts e referências externas são removidos. Trabalhe com cópias dos desenhos e guarde também o arquivo de projeto `.traceanimator`; exportar SVG não substitui salvar o projeto. Sem gravação, adicione um quadro para registrar os ajustes antes de salvar.

A v0.18.5 usa tema AMOLED preto e branco na interface, preservando as cores dos desenhos e o fundo quadriculado do palco. O tempo atual continua visível junto ao slider e aos botões em todas as abas.

### v0.18.6 — Suavização entre quadros

Selecione a forma ou grupo, toque no quadro inicial na linha do tempo e escolha **Linear**, **Entrada suave**, **Saída suave** ou **Entrada e saída suaves** no painel de propriedades; **Aplicar** afeta somente o trecho até o próximo quadro dessa trilha. Linear continua sendo o padrão, inclusive em projetos antigos. A suavização é preservada ao salvar/abrir projetos e exportada em SVG animado por curvas `keySplines`.


### Painel Objetos (v0.9)

No celular em pé, o palco fica visível acima da lista. Toque no nome de uma parte ou no botão + para destacá-la no desenho com uma moldura rosa. Grupos também podem ser destacados. A moldura é apenas uma ajuda visual e não aparece no SVG exportado ou no projeto. Feche o painel para voltar à linha do tempo e às propriedades.

Abra **Objetos** para ver o desenho em ordem de trás para frente. Toque num nome para selecionar; marque o botão + em dois ou mais objetos vizinhos para agrupá-los. Selecione o grupo para desagrupar. O campo de nome altera somente o nome no painel, sem modificar o ID SVG. Use **Para trás/Para frente** para alterar a sobreposição e **Entrar/Sair** para mover objetos entre grupos. Para entrar, o objeto deve estar imediatamente depois do grupo; para sair, deve ser o último dentro dele, preservando a ordem de desenho. As trilhas permanecem nas formas, e grupos têm trilhas próprias: selecione o grupo na lista, feche o painel e adicione quadros de posição, rotação, escala e opacidade. Também é possível arrastar o grupo pelo palco. O pivô inicial é o centro do grupo e ainda não pode ser editado. Desagrupar e mudar a composição de um grupo animado é bloqueado para preservar o movimento. Por segurança, alterações estruturais são bloqueadas em SVGs com folhas de estilo ou em grupos com transformações, efeitos ou referências que possam mudar sua aparência. Salve um projeto para manter quadros e organização editáveis.

### Controles deslizantes (v0.11)

Selecione uma forma ou grupo e arraste os controles de posição, rotação, escala e opacidade para visualizar os ajustes. A alteração só entra na animação ao tocar em **Adicionar quadro**. Para precisão, use **Editar número** junto ao controle. Os controles acompanham a seleção e a linha do tempo; posição e rotação ampliam sua faixa quando necessário.

### Controle fino e pivô (v0.12)

Os sliders usam faixas menores e valores numéricos opcionais. Selecione uma forma ou grupo e arraste o alvo amarelo no palco para alterar o pivô. As poses dos quadros existentes são compensadas para evitar saltos; entre quadros o movimento pode mudar. Ao ajustar o pivô entre quadros, um quadro é inserido no tempo atual para manter a pose. Guarde uma cópia do projeto antes de experimentar.

### Controles simplificados (v0.13)

Os botões de ajuste por setas foram removidos. Permanecem os sliders de passo fino (0,1), a edição numérica opcional e o pivô editável, além dos controles Mouse touch para operação em telas sensíveis ao toque.

### v0.18.1

Mais espaço para a linha do tempo e as propriedades; a barra de controles foi posicionada abaixo do canvas para liberar espaço à linha do tempo.


### Candidata local: deformação independente por eixo

Esta cópia experimental acrescenta controles de **Deformação horizontal/vertical (%)**. Eles são multiplicadores da escala uniforme existente: 100% mantém o comportamento anterior; por exemplo, Escala 100%, horizontal 130% e vertical 75% geram `scale(1.3 0.75)`. Use os controles em um quadro-chave e toque em **Adicionar quadro**. A interpolação/reprodução anima ambos os eixos e a exportação cria `animateTransform` de escala com dois valores.

Compatibilidade: os projetos antigos continuam no formato `traceanimator` versão 1 e, quando `scaleX`/`scaleY` não existem, ambos são tratados como 100%; salvar novamente os completa. A faixa segura atual é 10–300% por eixo, com edição numérica opcional. O recurso foi desenvolvido apenas nesta cópia de integração; não constitui publicação nem alteração da árvore principal. Consulte `docs/axis-deformation-integration.md` para testes, limites e roteiro de integração.
