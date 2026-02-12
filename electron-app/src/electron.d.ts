export interface ElectronAPI {
    selectFiles: () => Promise<string[]>;
    selectOutput: () => Promise<string | null>;
    processImage: (args: { inputPath: string; outputPath: string; marginRatio: number }) => Promise<string>;
}

declare global {
    interface Window {
        electronAPI: ElectronAPI;
    }
}
