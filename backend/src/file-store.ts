import { writeFileSync, readFileSync, existsSync } from 'node:fs';
import { Store } from './store.js';
import type { BackendFeature } from './store.js';
import type { FeatureEvent } from '@specs/shared';

// ---------------------------------------------------------------------------
// FileStore: mesma API de Store, mas persiste em um arquivo JSON.
// ---------------------------------------------------------------------------

interface FileSnapshot {
  features: BackendFeature[];
  events: FeatureEvent[];
  idCounter: number;
}

export class FileStore {
  private readonly mem: Store;
  private readonly filePath: string;
  private idCounter = 0;

  constructor(filePath: string) {
    this.filePath = filePath;
    this.mem = new Store();
    if (existsSync(filePath)) {
      const snapshot = JSON.parse(readFileSync(filePath, 'utf-8')) as FileSnapshot;
      for (const feature of snapshot.features) this.mem.add(feature);
      for (const event of snapshot.events) this.mem.appendEvent(event);
      // deriva o contador do maior id de feature existente (F-###)
      this.idCounter = snapshot.features.reduce((max, f) => {
        const m = /^F-(\d+)$/.exec(f.id);
        return m ? Math.max(max, Number(m[1])) : max;
      }, 0);
      for (let i = 0; i < this.idCounter; i++) this.mem.nextId();
    }
  }

  get features(): Map<string, BackendFeature> {
    return this.mem.features;
  }

  get events(): FeatureEvent[] {
    return this.mem.events;
  }

  add(feature: BackendFeature): void {
    this.mem.add(feature);
    this.persist();
  }

  get(id: string): BackendFeature | undefined {
    return this.mem.get(id);
  }

  listByState(state: BackendFeature['state']): BackendFeature[] {
    return this.mem.listByState(state);
  }

  all(): BackendFeature[] {
    return this.mem.all();
  }

  setState(id: string, state: BackendFeature['state']): void {
    this.mem.setState(id, state);
    this.persist();
  }

  appendEvent(event: FeatureEvent): void {
    this.mem.appendEvent(event);
    this.persist();
  }

  listAvailable(): BackendFeature[] {
    return this.mem.listAvailable();
  }

  claim(id: string, by: string): void {
    this.mem.claim(id, by);
    this.persist();
  }

  assignReviewer(id: string, reviewer: string): void {
    this.mem.assignReviewer(id, reviewer);
    this.persist();
  }

  setF0(id: string, status: 'pending' | 'answered'): void {
    this.mem.setF0(id, status);
    this.persist();
  }

  nextId(): string {
    const id = this.mem.nextId();
    this.idCounter += 1;
    this.persist();
    return id;
  }

  close(): void {
    this.persist();
  }

  private persist(): void {
    const snapshot: FileSnapshot = {
      features: this.mem.all(),
      events: this.mem.events,
      idCounter: this.idCounter,
    };
    writeFileSync(this.filePath, JSON.stringify(snapshot, null, 2), 'utf-8');
  }
}