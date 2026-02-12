import { contextBridge, ipcRenderer } from 'electron';

contextBridge.exposeInMainWorld('electronAPI', {
    selectFiles: () => ipcRenderer.invoke('dialog:openFile'),
    selectOutput: () => ipcRenderer.invoke('dialog:openDirectory'),
    processImage: (args) => ipcRenderer.invoke('python:process', args),
});
