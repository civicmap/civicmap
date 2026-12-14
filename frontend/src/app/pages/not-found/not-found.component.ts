import { Component } from '@angular/core';
import { RouterLink } from '@angular/router';

@Component({
  selector: 'app-not-found',
  imports: [RouterLink],
  template: `
    <h1>Pagina nu există</h1>
    <a routerLink="/harta">Înapoi la hartă</a>
  `,
  styles: ':host { display: block; padding: 24px; }',
})
export class NotFoundComponent {}
