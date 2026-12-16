import { Routes } from '@angular/router';
import { NotFoundComponent } from './pages/not-found/not-found.component';
import { PlaceholderComponent } from './pages/placeholder/placeholder.component';

// Paginile cu PlaceholderComponent se înlocuiesc pe măsură ce sunt implementate.
export const routes: Routes = [
  { path: '', redirectTo: 'harta', pathMatch: 'full' },
  {
    path: 'harta',
    title: 'Hartă | CivicMAP',
    // ArcGIS este o bibliotecă mare, deci se încarcă doar pe pagina cu harta.
    loadComponent: () => import('./pages/map/map.component').then((m) => m.MapComponent),
  },
  {
    path: 'raporteaza',
    title: 'Raportează o problemă | CivicMAP',
    component: PlaceholderComponent,
    data: { heading: 'Raportează o problemă' },
  },
  {
    path: 'raportarile-mele',
    title: 'Raportările mele | CivicMAP',
    component: PlaceholderComponent,
    data: { heading: 'Raportările mele' },
  },
  {
    path: 'admin',
    title: 'Administrare | CivicMAP',
    component: PlaceholderComponent,
    data: { heading: 'Administrare' },
  },
  {
    path: 'autentificare',
    title: 'Autentificare | CivicMAP',
    component: PlaceholderComponent,
    data: { heading: 'Autentificare' },
  },
  {
    path: 'inregistrare',
    title: 'Înregistrare | CivicMAP',
    component: PlaceholderComponent,
    data: { heading: 'Înregistrare' },
  },
  { path: '**', title: 'Pagină inexistentă | CivicMAP', component: NotFoundComponent },
];
