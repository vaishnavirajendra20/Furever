export interface QueuedSighting {
  id: string;
  file: Blob;
  filename: string;
  workflow: "new" | "existing";
  code: string;
  neighbourhood: string;
  consent: boolean;
  createdAt: string;
}

const DATABASE = "furever-offline";
const STORE = "sightings";

function openQueue(): Promise<IDBDatabase> {
  return new Promise((resolve, reject) => {
    const request = indexedDB.open(DATABASE, 1);
    request.onupgradeneeded = () => request.result.createObjectStore(STORE, { keyPath: "id" });
    request.onsuccess = () => resolve(request.result);
    request.onerror = () => reject(request.error ?? new Error("offline queue unavailable"));
  });
}

export async function enqueueSighting(item: Omit<QueuedSighting, "id" | "createdAt">): Promise<void> {
  const db = await openQueue();
  await new Promise<void>((resolve, reject) => {
    const transaction = db.transaction(STORE, "readwrite");
    transaction.objectStore(STORE).put({ ...item, id: crypto.randomUUID(), createdAt: new Date().toISOString() });
    transaction.oncomplete = () => resolve();
    transaction.onerror = () => reject(transaction.error ?? new Error("could not queue sighting"));
  });
  db.close();
}

export async function listQueuedSightings(): Promise<QueuedSighting[]> {
  const db = await openQueue();
  return new Promise((resolve, reject) => {
    const request = db.transaction(STORE, "readonly").objectStore(STORE).getAll();
    request.onsuccess = () => {
      db.close();
      resolve(request.result as QueuedSighting[]);
    };
    request.onerror = () => {
      db.close();
      reject(request.error ?? new Error("could not read offline queue"));
    };
  });
}

export async function removeQueuedSighting(id: string): Promise<void> {
  const db = await openQueue();
  await new Promise<void>((resolve, reject) => {
    const transaction = db.transaction(STORE, "readwrite");
    transaction.objectStore(STORE).delete(id);
    transaction.oncomplete = () => resolve();
    transaction.onerror = () => reject(transaction.error ?? new Error("could not remove queued sighting"));
  });
  db.close();
}
