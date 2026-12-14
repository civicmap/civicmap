import { TestBed } from '@angular/core/testing';
import { provideRouter, Router, withComponentInputBinding } from '@angular/router';
import { AppComponent } from './app.component';
import { routes } from './app.routes';

describe('AppComponent', () => {
  async function render(url: string) {
    TestBed.configureTestingModule({
      imports: [AppComponent],
      providers: [provideRouter(routes, withComponentInputBinding())],
    });
    const fixture = TestBed.createComponent(AppComponent);
    await TestBed.inject(Router).navigateByUrl(url);
    await fixture.whenStable();
    return fixture.nativeElement as HTMLElement;
  }

  it('marchează linkul paginii curente', async () => {
    const page = await render('/raportarile-mele');
    expect(page.querySelector('nav .active')?.textContent).toContain('Raportările mele');
    expect(page.querySelector('h1')?.textContent).toContain('Raportările mele');
  });

  it('afișează pagina 404 pentru o rută necunoscută', async () => {
    const page = await render('/nu-exista');
    expect(page.querySelector('h1')?.textContent).toContain('Pagina nu există');
  });
});
