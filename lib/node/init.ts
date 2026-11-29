// Initialize ASAR support in fs module.
import { wrapChildProcessWithAsar, wrapFsWithAsar } from './asar-fs-wrapper';

import type * as cp from 'child_process';
wrapFsWithAsar(require('fs'));

const wrapChildProcess = (childProcess: typeof cp) => {
  wrapChildProcessWithAsar(childProcess);
  // Hook child_process.fork.
  const originalFork = childProcess.fork;
  childProcess.fork = (modulePath, args?, options?: cp.ForkOptions) => {
    // Parse optional args.
    if (args == null) {
      args = [];
    } else if (typeof args === 'object' && !Array.isArray(args)) {
      options = args as cp.ForkOptions;
      args = [];
    }
    // Fallback to original fork to report arg type errors.
    if (
      typeof modulePath !== 'string' ||
      !Array.isArray(args) ||
      (typeof options !== 'object' && typeof options !== 'undefined')
    ) {
      return originalFork(modulePath, args, options);
    }
    // When forking a child script, we setup a special environment to make
    // the electron binary run like upstream Node.js. With the runAsNode fuse
    // disabled that environment is ignored and the child would start another
    // copy of the app instead, so refuse up front.
    if (!process._linkedBinding('electron_common_features').isRunAsNodeEnabled()) {
      throw new Error(
        'child_process.fork() is not supported when the runAsNode fuse is disabled; use utilityProcess.fork() instead'
      );
    }
    options = options ?? {};
    options.env = Object.create(options.env || process.env);
    options.env!.ELECTRON_RUN_AS_NODE = '1';
    // On mac the child script runs in helper executable.
    if (!options.execPath && process.platform === 'darwin') {
      options.execPath = process.helperExecPath;
    }
    return originalFork(modulePath, args, options);
  };

  // Hand crashpad's handler to ELECTRON_RUN_AS_NODE children so their crashes are
  // reported too; shell/app/node_main.cc reads these back. Every async spawn goes
  // through ChildProcess.prototype.spawn and every sync one through spawnSync,
  // both with the normalized file and envPairs.
  if (process.platform === 'linux') {
    const { getCrashdumpSignalFD, getCrashpadHandlerPID } = process._linkedBinding('electron_common_crashpad_support');
    const childProcess = require('internal/child_process') as typeof import('@node/lib/internal/child_process');
    // Invalid options are left for Node's own validation to reject.
    const addCrashpadEnv = (options: any) => {
      if (
        options?.file !== process.execPath ||
        !Array.isArray(options.envPairs) ||
        !options.envPairs.some((pair: unknown) => typeof pair === 'string' && pair.startsWith('ELECTRON_RUN_AS_NODE='))
      ) {
        return;
      }
      const fd = getCrashdumpSignalFD();
      const pid = getCrashpadHandlerPID();
      if (fd !== -1 && pid !== -1) {
        options.envPairs.push(`CRASHDUMP_SIGNAL_FD=${fd}`, `CRASHPAD_HANDLER_PID=${pid}`);
      }
    };
    const { spawn } = childProcess.ChildProcess.prototype;
    childProcess.ChildProcess.prototype.spawn = function (options: any) {
      addCrashpadEnv(options);
      return spawn.call(this, options);
    };
    const { spawnSync } = childProcess;
    childProcess.spawnSync = (options: any) => {
      addCrashpadEnv(options);
      return spawnSync(options);
    };
  }
};

// Windows apps that do not use child processes need not load their network
// dependencies during bootstrap. Hook the builtin itself so internal require,
// public require, getBuiltinModule and ESM all see the wrapped exports before
// their first use. Other platforms retain their existing eager initialization.
type ChildProcessBuiltin = {
  loaded: boolean;
  compileForInternalLoader: () => typeof cp;
};
const { BuiltinModule } = require('internal/bootstrap/realm') as {
  BuiltinModule: { map: Map<string, ChildProcessBuiltin> };
};
const childProcessBuiltin = BuiltinModule.map.get('child_process')!;
if (process.platform !== 'win32' || childProcessBuiltin.loaded) {
  wrapChildProcess(require('child_process'));
} else {
  const compile = childProcessBuiltin.compileForInternalLoader;
  let wrapped = false;
  const compileAndWrap = function (this: ChildProcessBuiltin) {
    const exports = compile.call(this);
    // A recursive load may return incomplete exports. Wait for the outer load.
    if (this.loaded && !wrapped) {
      wrapped = true;
      if (this.compileForInternalLoader === compileAndWrap) {
        // Restore the inherited loader method; subsequent loads have no hook.
        Reflect.deleteProperty(this, 'compileForInternalLoader');
      }
      wrapChildProcess(exports);
    }
    return exports;
  };
  childProcessBuiltin.compileForInternalLoader = compileAndWrap;
}

// Prevent Node from adding paths outside this app to search paths.
import path = require('path'); // oxlint-disable-line import/first
const Module = require('module') as NodeJS.ModuleInternal;
const resourcesPathWithTrailingSlash = process.resourcesPath + path.sep;
const originalNodeModulePaths = Module._nodeModulePaths;
Module._nodeModulePaths = function (from) {
  const paths: string[] = originalNodeModulePaths(from);
  const fromPath = path.resolve(from) + path.sep;
  // If "from" is outside the app then we do nothing.
  if (fromPath.startsWith(resourcesPathWithTrailingSlash)) {
    return paths.filter(function (candidate) {
      return candidate.startsWith(resourcesPathWithTrailingSlash);
    });
  } else {
    return paths;
  }
};
