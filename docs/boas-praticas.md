# Boas práticas para o TraceAnimator

Pesquisa inicial de 10 práticas, não uma lista de 500 nem uma auditoria de conformidade. As prioridades abaixo são propostas, não uma garantia de que cada item esteja ausente ou implementado. Os recursos devem preservar projetos existentes e ser verificados no celular antes de serem considerados concluídos.

1. **Alvos de toque adequados:** aumentar ou espaçar controles pequenos sem roubar espaço do palco. [WCAG: tamanho dos alvos](https://www.w3.org/WAI/WCAG22/Understanding/target-size-minimum.html).
2. **Alternativas ao arrasto:** oferecer formas de executar operações de precisão sem arrastar. [WCAG: movimentos de arrastar](https://www.w3.org/WAI/WCAG22/Understanding/dragging-movements.html).
3. **Alternativas a gestos complexos:** manter controles acessíveis para funções também disponíveis por gestos. [WCAG: gestos de ponteiro](https://www.w3.org/TR/WCAG22/#pointer-gestures).
4. **Foco visível:** indicar claramente o foco de teclado. [WCAG: foco visível](https://www.w3.org/WAI/WCAG22/Understanding/focus-visible.html).
5. **Sliders legíveis:** exibir valores e disponibilizar entrada numérica opcional para precisão. [Material: sliders](https://m3.material.io/components/sliders/guidelines).
6. **Timeline clara:** distinguir quadro atual, quadros-chave, camadas e suas denominações. [Harmony: Timeline](https://docs.toonboom.com/help/harmony-27/advanced/reference/view/timeline-view.html).
7. **Hierarquia não destrutiva:** separar transformações e ilustrações sempre que possível. [Harmony: pegs](https://docs.toonboom.com/help/harmony-27/premium/rigging/add-peg.html).
8. **Quadros-chave previsíveis:** deixar claro onde começa e termina cada interpolação. [Harmony: animar com quadros-chave](https://docs.toonboom.com/help/harmony-27/essentials/motion-path/animate-keyframe.html).
9. **Suavização ajustável:** permitir definir como a velocidade varia entre quadros. [Harmony: easing](https://docs.toonboom.com/help/harmony-27/essentials/cut-out-animation/set-ease-multiple-parameter.html).
10. **Referências visuais opcionais:** avaliar onion skin configurável quando houver fluxo em que ajude, sem ocupar o palco por padrão. [Harmony: Onion Skin](https://docs.toonboom.com/help/harmony-27/premium/reference/view/onion-skin-view.html).

## Aplicação nesta versão

A v0.18.6 introduz quatro modos de suavização por trecho; identifica os quadros de início e fim, mantém linear como padrão e preserva o ajuste nos projetos e na exportação SVG compatível com SMIL. O seletor mantém o foco visível e o tema AMOLED. As demais sugestões requerem análise, implementação e testes específicos; não são declaradas concluídas.
