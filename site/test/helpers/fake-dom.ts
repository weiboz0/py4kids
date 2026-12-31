/**
 * A stand-in for the little of the DOM that `scripts/program-item.ts` and `run-support.ts` build, so that
 * vitest can run them, and what a polite live region would be told: every change of text that is under it
 * and not under an `aria-live="off"` of its own.
 */
type Child = FakeNode | string;

export class FakeNode {
  children: Child[] = [];
  parent: FakeNode | null = null;
  attributes = new Map<string, string>();
  dataset: Record<string, string> = {};
  className = '';
  hidden = false;
  open = false;
  readonly tag: string;
  private readonly told: (text: string) => void;
  constructor(tag: string, told: (text: string) => void) {
    this.tag = tag;
    this.told = told;
  }
  setAttribute(name: string, value: string): void {
    this.attributes.set(name, value);
  }
  get textContent(): string {
    return this.children.map((c) => (typeof c === 'string' ? c : c.textContent)).join('');
  }
  set textContent(text: string) {
    this.replaceChildren(text);
  }
  set innerHTML(html: string) {
    this.replaceChildren(html.replace(/<[^>]*>/g, ''));
  }
  append(...nodes: Child[]): void {
    this.add(nodes, this.children.length);
  }
  prepend(...nodes: Child[]): void {
    this.add(nodes, 0);
  }
  replaceChildren(...nodes: Child[]): void {
    this.children = [];
    this.add(nodes, 0);
  }
  remove(): void {
    if (this.parent) this.parent.children = this.parent.children.filter((c) => c !== this);
    this.parent = null;
  }
  replaceWith(node: FakeNode): void {
    const { parent } = this;
    if (!parent) return;
    const at = parent.children.indexOf(this);
    this.remove();
    parent.add([node], at);
  }
  /** Every node under this one, itself included. */
  all(): FakeNode[] {
    return [this, ...this.children.flatMap((c) => (typeof c === 'string' ? [] : c.all()))];
  }
  private add(nodes: Child[], at: number): void {
    for (const node of nodes) if (typeof node !== 'string') node.parent = this;
    this.children.splice(at, 0, ...nodes);
    if (!this.isLive()) return;
    for (const node of nodes) {
      const text = typeof node === 'string' ? node : node.spoken();
      if (text !== '') this.told(text);
    }
  }
  /** Is this node connected to a polite region, with no `off` between them? */
  private isLive(): boolean {
    const own = this.attributes.get('aria-live');
    return own !== undefined ? own === 'polite' : (this.parent?.isLive() ?? false);
  }
  private spoken(): string {
    return this.attributes.get('aria-live') === 'off' ? '' : this.children.map((c) => (typeof c === 'string' ? c : c.spoken())).join('');
  }
}

/** A `document` and a polite region; `told` is what the region was told, in order. */
export function fakeDom(): { document: object; region: FakeNode; told: string[] } {
  const told: string[] = [];
  const make = (tag: string) => new FakeNode(tag, (text) => told.push(text));
  const region = make('div');
  region.setAttribute('aria-live', 'polite');
  return { document: { createElement: make, createTextNode: (text: string) => text, querySelector: () => null }, region, told };
}
