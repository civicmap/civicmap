import { Component, input } from '@angular/core';

@Component({
  selector: 'app-placeholder',
  template: `
    <h1>{{ heading() }}</h1>
    <p>Pagina este în lucru.</p>
  `,
  styles: ':host { display: block; padding: 24px; }',
})
export class PlaceholderComponent {
  // Vine din `data` al rutei.
  readonly heading = input.required<string>();
}
