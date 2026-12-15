# TraceAnimator

Protótipo de editor de animação vetorial que abre SVGs, permite criar quadros-chave e exportar SVG animado. Inclui mouse touch e movimento do palco.

## Abrir

Baixe os arquivos preservando as pastas e abra `index.html` em um navegador compatível. Não depende de servidor nem de pacotes para executar; alguns navegadores podem restringir arquivos locais.

## Gerar um único HTML offline

Em um ambiente com Python 3, execute `python3 build_offline.py`. O resultado é `dist/TraceAnimator.html`. A geração usa somente a biblioteca padrão.

## Estrutura

- `src/editor-*.js`: núcleo do editor, animação e projetos (carregados em ordem).
- `src/mouse-touch.js`: ponteiro virtual e botões.
- `src/palco.js`: movimentação da visualização.
- `styles/`: estilos correspondentes.
- `tests/`: testes opcionais com Python e Playwright, que exigem navegador compatível.

## Limitações

É um protótipo, ainda sem ferramenta caneta. Alguns SVGs complexos podem ser alterados na importação. Trabalhe com cópias dos desenhos e guarde também o arquivo de projeto `.traceanimator`; exportar SVG não substitui salvar o projeto.
