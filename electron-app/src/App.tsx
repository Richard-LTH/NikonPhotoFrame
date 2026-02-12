import { useState } from 'react';
import { Upload, FolderOpen, Image as ImageIcon, Trash2, Settings, Play, CheckCircle, AlertCircle } from 'lucide-react';

interface FileItem {
  path: string;
  status: 'pending' | 'processing' | 'success' | 'error';
  message?: string;
}

function App() {
  const [files, setFiles] = useState<FileItem[]>([]);
  const [outputDir, setOutputDir] = useState<string>('');
  const [margin, setMargin] = useState<number>(0.08);
  const [isProcessing, setIsProcessing] = useState(false);
  const [progress, setProgress] = useState(0);

  const handleAddFiles = async () => {
    const paths = await window.electronAPI.selectFiles();
    if (paths && paths.length > 0) {
      const newFiles = paths
        .filter(path => !files.some(f => f.path === path))
        .map(path => ({ path, status: 'pending' } as FileItem));
      setFiles([...files, ...newFiles]);
    }
  };

  const handleSelectOutput = async () => {
    const path = await window.electronAPI.selectOutput();
    if (path) {
      setOutputDir(path);
    }
  };

  const handleRemoveFile = (path: string) => {
    setFiles(files.filter(f => f.path !== path));
  };

  const handleClear = () => {
    setFiles([]);
    setProgress(0);
  };

  const handleProcess = async () => {
    if (files.length === 0) return;

    setIsProcessing(true);
    setProgress(0);

    let processedCount = 0;
    const total = files.length;

    const newFiles = [...files]; // Clone to update status

    for (let i = 0; i < total; i++) {
      const file = newFiles[i];
      if (file.status === 'success') {
        processedCount++;
        continue;
      }

      // Update running status
      newFiles[i] = { ...file, status: 'processing' };
      setFiles([...newFiles]);

      try {
        await window.electronAPI.processImage({
          inputPath: file.path,
          outputPath: outputDir,
          marginRatio: margin
        });
        newFiles[i] = { ...file, status: 'success' };
        processedCount++;
      } catch (error) {
        console.error(error);
        newFiles[i] = { ...file, status: 'error', message: String(error) };
      }

      setFiles([...newFiles]);
      setProgress((processedCount / total) * 100);
    }

    setIsProcessing(false);
  };

  return (
    <div className="flex h-screen bg-gray-50 text-gray-800 font-sans">
      {/* Sidebar: Settings */}
      <div className="w-80 bg-white border-r border-gray-200 p-6 flex flex-col shadow-sm">
        <h1 className="text-xl font-bold mb-8 flex items-center text-gray-900">
          <ImageIcon className="w-6 h-6 mr-2 text-blue-600" />
          Photo Frame
        </h1>

        <div className="space-y-6 flex-1">
          {/* Margin Setting */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2 flex items-center">
              <Settings className="w-4 h-4 mr-2" />
              Margin Ratio
            </label>
            <div className="flex items-center space-x-4">
              <input
                type="range"
                min="0.03"
                max="0.18"
                step="0.01"
                value={margin}
                onChange={(e) => setMargin(parseFloat(e.target.value))}
                className="flex-1 h-2 bg-gray-200 rounded-lg appearance-none cursor-pointer accent-blue-600"
              />
              <span className="text-sm font-mono bg-gray-100 px-2 py-1 rounded w-12 text-center text-gray-600">
                {margin.toFixed(2)}
              </span>
            </div>
          </div>

          {/* Output Setting */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2 flex items-center">
              <FolderOpen className="w-4 h-4 mr-2" />
              Output Folder
            </label>
            <div className="flex space-x-2">
              <input
                type="text"
                value={outputDir}
                className="flex-1 text-sm border border-gray-300 rounded px-3 py-2 bg-gray-50 text-gray-500"
                placeholder="Same as input"
                readOnly
              />
              <button
                onClick={handleSelectOutput}
                className="px-3 py-2 bg-gray-100 hover:bg-gray-200 rounded border border-gray-300 text-gray-600 transition-colors"
              >
                ...
              </button>
            </div>
            <p className="text-xs text-gray-500 mt-1">Leave empty to use source folder.</p>
          </div>
        </div>

        {/* Footer info */}
        <div className="mt-auto pt-6 border-t border-gray-100 text-xs text-gray-400 text-center">
          Nikon Photo Frame v2.0
        </div>
      </div>

      {/* Main Content */}
      <div className="flex-1 flex flex-col overflow-hidden bg-gray-50/50">
        {/* Header / Stats */}
        <div className="h-16 border-b border-gray-200 bg-white/70 backdrop-blur px-8 flex items-center justify-between">
          <div className="text-sm font-medium text-gray-500">
            {files.length} photos selected
          </div>
          <div className="space-x-4">
            <button
              onClick={handleClear}
              disabled={isProcessing || files.length === 0}
              className="text-sm text-gray-500 hover:text-red-500 transition-colors disabled:opacity-50"
            >
              Clear List
            </button>
            <button
              onClick={handleAddFiles}
              disabled={isProcessing}
              className="px-4 py-2 bg-white border border-gray-300 shadow-sm rounded-md text-sm font-medium hover:bg-gray-50 transition flex items-center disabled:opacity-50"
            >
              <Upload className="w-4 h-4 mr-2" />
              Add Photos
            </button>
          </div>
        </div>

        {/* File List */}
        <div className="flex-1 overflow-y-auto p-8">
          {files.length === 0 ? (
            <div
              className="h-full border-2 border-dashed border-gray-300 rounded-xl flex flex-col items-center justify-center text-gray-400 bg-white/50 hover:bg-white/80 transition-colors cursor-pointer"
              onClick={handleAddFiles}
            >
              <Upload className="w-12 h-12 mb-4 text-gray-300" />
              <p className="text-lg font-medium">Click to add photos</p>
              <p className="text-sm">Supports JPG, PNG, RAW (NEF, ARW, etc)</p>
            </div>
          ) : (
            <div className="grid grid-cols-1 gap-2">
              {files.map((file) => (
                <div key={file.path} className="flex items-center p-3 bg-white rounded-lg shadow-sm border border-gray-100 group">
                  <div className="w-10 h-10 bg-gray-100 rounded flex items-center justify-center mr-4">
                    <ImageIcon className="w-5 h-5 text-gray-500" />
                  </div>
                  <div className="flex-1 min-w-0">
                    <p className="text-sm font-medium text-gray-900 truncate" title={file.path}>
                      {file.path.split('/').pop()}
                    </p>
                    <p className="text-xs text-gray-400 truncate">{file.path}</p>
                  </div>
                  <div className="ml-4 flex items-center space-x-4">
                    {/* Status Icons */}
                    {file.status === 'success' && <CheckCircle className="w-5 h-5 text-green-500" />}
                    {file.status === 'error' && (
                      <div title={file.message}>
                        <AlertCircle className="w-5 h-5 text-red-500" />
                      </div>
                    )}
                    {file.status === 'processing' && (
                      <div className="w-5 h-5 border-2 border-blue-500 border-t-transparent rounded-full animate-spin"></div>
                    )}
                    {file.status === 'pending' && !isProcessing && (
                      <button
                        onClick={() => handleRemoveFile(file.path)}
                        className="text-gray-400 hover:text-red-500 opacity-0 group-hover:opacity-100 transition-opacity"
                      >
                        <Trash2 className="w-4 h-4" />
                      </button>
                    )}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Bottom Bar: Action */}
        <div className="h-20 bg-white border-t border-gray-200 px-8 flex items-center justify-between">
          <div className="flex-1 mr-8">
            {/* Progress Bar */}
            {isProcessing || progress > 0 ? (
              <div className="w-full">
                <div className="flex justify-between text-xs text-gray-500 mb-1">
                  <span>{isProcessing ? 'Processing in progress...' : 'Completed'}</span>
                  <span>{Math.round(progress)}%</span>
                </div>
                <div className="h-2 bg-gray-100 rounded-full overflow-hidden">
                  <div
                    className="h-full bg-blue-600 transition-all duration-300 ease-out rounded-full"
                    style={{ width: `${progress}%` }}
                  />
                </div>
              </div>
            ) : (
              <div className="text-sm text-gray-400">Ready to start</div>
            )}
          </div>

          <button
            onClick={handleProcess}
            disabled={isProcessing || files.length === 0}
            className={`
              px-8 py-3 rounded-lg font-semibold text-white shadow-lg flex items-center transition-all duration-200
              ${isProcessing || files.length === 0
                ? 'bg-gray-300 cursor-not-allowed shadow-none'
                : 'bg-blue-600 hover:bg-blue-700 hover:shadow-blue-500/30 active:transform active:scale-95'}
            `}
          >
            {isProcessing ? (
              <div className="w-5 h-5 border-2 border-white/50 border-t-white rounded-full animate-spin mr-2"></div>
            ) : (
              <Play className="w-5 h-5 mr-2 fill-current" />
            )}
            {isProcessing ? 'Processing' : 'Start Batch'}
          </button>
        </div>
      </div>
    </div>
  );
}

export default App;
