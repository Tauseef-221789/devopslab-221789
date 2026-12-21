import { Type } from '@angular/core';
import { ComponentFixture, TestBed } from '@angular/core/testing';
import { HeaderComponent } from './header/header.component';
import { QuickMetricsComponent } from './quick-metrics/quick-metrics.component';
import { FeatureComparisonComponent } from './feature-comparison/feature-comparison.component';
import { StatisticalSignificanceComponent } from './statistical-significance/statistical-significance.component';

function create<T>(type: Type<T>): ComponentFixture<T> {
  const fixture = TestBed.createComponent(type);
  fixture.detectChanges();
  return fixture;
}

describe('QuickMetricsComponent', () => {
  it('renders one card per metric with label and value', () => {
    const fixture = create(QuickMetricsComponent);
    const text: string = fixture.nativeElement.textContent;
    expect(fixture.componentInstance.cards.length).toBe(8);
    expect(fixture.nativeElement.querySelectorAll('.grid > div').length).toBe(8);
    expect(text).toContain('Accuracy');
    expect(text).toContain('0.90');
    expect(text).toContain('~4.08M rows');
  });

  it('shows a delta badge only for cards that define one', () => {
    const fixture = create(QuickMetricsComponent);
    expect(fixture.nativeElement.querySelectorAll('.rounded-full').length).toBe(
      fixture.componentInstance.cards.filter((c) => !!c.delta).length
    );
    fixture.componentInstance.cards = [{ label: 'X', value: '1', delta: '+5%', deltaType: 'good' }];
    fixture.detectChanges();
    const badge = fixture.nativeElement.querySelector('.rounded-full') as HTMLElement;
    expect(badge.textContent).toContain('+5%');
    expect(badge.classList).toContain('bg-green-100');
  });
});

describe('FeatureComparisonComponent', () => {
  it('starts on the paper-style set and flags the 7 leakage features', () => {
    const fixture = create(FeatureComparisonComponent);
    const c = fixture.componentInstance;
    expect(c.activeSet).toBe('paper_style');
    expect(c.groups.length).toBe(2);
    expect(c.groups.find((g) => g.leaky)?.features.length).toBe(7);
    expect(fixture.nativeElement.textContent).toContain('Paper-Style (21 features)');
    expect(fixture.nativeElement.textContent).toContain('TaxiIn');
  });

  it('shows only the 12 leak-free features after toggling to pre-departure', () => {
    const fixture = create(FeatureComparisonComponent);
    const buttons = fixture.nativeElement.querySelectorAll('button[role="tab"]') as NodeListOf<HTMLButtonElement>;
    buttons[1].click();
    fixture.detectChanges();
    const c = fixture.componentInstance;
    expect(c.activeSet).toBe('pre_departure');
    expect(c.groups.every((g) => !g.leaky)).toBeTrue();
    expect(buttons[1].getAttribute('aria-selected')).toBe('true');
    expect(fixture.nativeElement.textContent).toContain('Pre-Departure (12 features)');
    expect(fixture.nativeElement.textContent).not.toContain('LateAircraftDelay');
  });

  it('keeps feature counts consistent with the feature lists', () => {
    const c = create(FeatureComparisonComponent).componentInstance;
    for (const g of [...c.paperStyleGroups, ...c.preDepartureGroups]) {
      expect(g.count).toBe(g.features.length);
    }
  });
});

describe('StatisticalSignificanceComponent', () => {
  it('renders both test cards with statistic and p-value', () => {
    const fixture = create(StatisticalSignificanceComponent);
    const text: string = fixture.nativeElement.textContent;
    expect(fixture.componentInstance.cards.length).toBe(2);
    expect(text).toContain('Paired t-test');
    expect(text).toContain('t = 30.98');
    expect(text).toContain('McNemar Test');
    expect(text).toContain('Significant');
  });
});

describe('HeaderComponent', () => {
  it('is created and renders a template', () => {
    const fixture = create(HeaderComponent);
    expect(fixture.componentInstance).toBeTruthy();
    expect((fixture.nativeElement as HTMLElement).children.length).toBeGreaterThan(0);
  });
});
