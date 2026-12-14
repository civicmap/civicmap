import { Component } from '@angular/core';
import { MatButtonModule } from '@angular/material/button';
import { MatToolbarModule } from '@angular/material/toolbar';
import { RouterLink, RouterLinkActive, RouterOutlet } from '@angular/router';

interface NavLink {
  label: string;
  path: string;
}

@Component({
  selector: 'app-root',
  imports: [RouterOutlet, RouterLink, RouterLinkActive, MatToolbarModule, MatButtonModule],
  templateUrl: './app.component.html',
  styleUrl: './app.component.scss',
})
export class AppComponent {
  // Linkurile vor depinde de rol după ce există autentificarea (T20).
  protected readonly links: NavLink[] = [
    { label: 'Hartă', path: '/harta' },
    { label: 'Raportează', path: '/raporteaza' },
    { label: 'Raportările mele', path: '/raportarile-mele' },
    { label: 'Administrare', path: '/admin' },
  ];
}
