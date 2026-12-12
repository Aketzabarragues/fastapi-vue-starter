/**
 * Detecta las dependencias entre módulos del frontend con el compilador de
 * TypeScript: solo cuentan imports reales (estáticos, `export ... from`,
 * dinámicos `import('...')` y en posición de tipo); las menciones en
 * comentarios o cadenas no son dependencias.
 *
 * Uso:
 *   node analizar_imports.mjs               Escanea frontend/src entero y emite JSON
 *   node analizar_imports.mjs --archivo R   Analiza un solo fichero y emite JSON
 *
 * Escaneo: {"ficheros": [{"fichero": "frontend/src/...", "dependencias": ["auth"]}]}
 * con rutas relativas a la raíz del repositorio, ordenadas y deterministas.
 * --archivo: {"dependencias": ["auth"]}.
 *
 * Resuelve el alias `@` → `frontend/src` (el mismo de vite.config.ts y
 * tsconfig) y los imports relativos, y clasifica cada destino bajo
 * `src/modules/`: un subdirectorio indica el módulo; `base.ts` es la
 * infraestructura común; `index.ts` (o el propio `modules/`) es el registro,
 * que no es una dependencia de módulo. Los paquetes nudos (vue, pinia, ...)
 * y todo lo que cae fuera de `src/modules/` no cuentan.
 */
import { readdirSync, readFileSync } from 'node:fs';
import { dirname, join, relative, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

import { parse as parseSfc } from '@vue/compiler-sfc';
import ts from 'typescript';

const DIRECTORIO_SCRIPT = dirname(fileURLToPath(import.meta.url));
const RAIZ = resolve(DIRECTORIO_SCRIPT, '..', '..');
const SRC = join(RAIZ, 'frontend', 'src');
const DIRECTORIO_MODULOS = join(SRC, 'modules');
const PATRON_ANALIZABLE = /\.(ts|vue)$/;

/**
 * Nombre del módulo frontend de una ruta ya resuelta bajo `src/`, o null si
 * no es una dependencia de módulo (registro, fuera de modules/, etc.).
 */
function _modulo_de_ruta(ruta) {
  const relativo = relative(DIRECTORIO_MODULOS, ruta);
  if (relativo === '' || relativo.startsWith('..')) return null;
  const partes = relativo.split('/');
  if (partes.length > 1) return partes[0];
  // Fichero suelto en modules/: `base.ts` es infraestructura; `index.ts` es
  // el registro, que importar no es depender de un módulo.
  const nombre = partes[0].replace(/\.(ts|tsx|vue|js|mjs)$/, '');
  return nombre === 'index' ? null : nombre;
}

/** Ruta absoluta del destino de un especificador, o null si no es alias `@` ni relativo. */
function _resolver(especificador, directorio_fichero) {
  if (especificador.startsWith('@/')) return resolve(SRC, especificador.slice(2));
  if (especificador.startsWith('.')) return resolve(directorio_fichero, especificador);
  return null;
}

/** Especificadores de módulo de todos los imports del árbol de TypeScript. */
function _especificadores(arbol) {
  const encontrados = [];
  function visitar(nodo) {
    if (ts.isImportDeclaration(nodo) && ts.isStringLiteral(nodo.moduleSpecifier)) {
      encontrados.push(nodo.moduleSpecifier.text);
    } else if (
      ts.isExportDeclaration(nodo) &&
      nodo.moduleSpecifier &&
      ts.isStringLiteral(nodo.moduleSpecifier)
    ) {
      encontrados.push(nodo.moduleSpecifier.text);
    } else if (
      ts.isCallExpression(nodo) &&
      nodo.expression.kind === ts.SyntaxKind.ImportKeyword &&
      nodo.arguments.length > 0 &&
      ts.isStringLiteral(nodo.arguments[0])
    ) {
      encontrados.push(nodo.arguments[0].text);
    } else if (
      ts.isImportTypeNode(nodo) &&
      ts.isLiteralTypeNode(nodo.argument) &&
      ts.isStringLiteral(nodo.argument.literal)
    ) {
      encontrados.push(nodo.argument.literal.text);
    }
    ts.forEachChild(nodo, visitar);
  }
  visitar(arbol);
  return encontrados;
}

/** Contenido TypeScript de un fichero: el entero (.ts) o sus bloques .vue. */
function _fuentes_de(ruta) {
  if (!ruta.endsWith('.vue')) return [readFileSync(ruta, 'utf8')];
  const { descriptor, errors } = parseSfc(readFileSync(ruta, 'utf8'), { filename: ruta });
  if (errors.length > 0) {
    throw new Error(`SFC inválido en ${ruta}: ${errors.map((e) => e.message).join('; ')}`);
  }
  const bloques = [];
  if (descriptor.scriptSetup) bloques.push(descriptor.scriptSetup.content);
  if (descriptor.script) bloques.push(descriptor.script.content);
  return bloques;
}

/** Módulos frontend de los que depende un fichero, ordenados y sin repetir. */
function _analizar(ruta) {
  const directorio = dirname(ruta);
  const dependencias = new Set();
  for (const contenido of _fuentes_de(ruta)) {
    const arbol = ts.createSourceFile(
      ruta,
      contenido,
      ts.ScriptTarget.Latest,
      true,
      ts.ScriptKind.TS,
    );
    for (const especificador of _especificadores(arbol)) {
      const resuelta = _resolver(especificador, directorio);
      if (resuelta === null) continue;
      const modulo = _modulo_de_ruta(resuelta);
      if (modulo !== null) dependencias.add(modulo);
    }
  }
  return [...dependencias].sort();
}

/** Ficheros .ts/.vue del árbol, recursivos y sin node_modules. */
function _listar(ruta) {
  const salida = [];
  for (const entrada of readdirSync(ruta, { withFileTypes: true })) {
    if (entrada.name === 'node_modules') continue;
    const completa = join(ruta, entrada.name);
    if (entrada.isDirectory()) salida.push(..._listar(completa));
    else if (PATRON_ANALIZABLE.test(entrada.name)) salida.push(completa);
  }
  return salida.sort();
}

const [modo, argumento] = process.argv.slice(2);
try {
  if (modo === '--archivo') {
    if (!argumento) throw new Error('Uso: analizar_imports.mjs --archivo <ruta>');
    console.log(JSON.stringify({ dependencias: _analizar(argumento) }));
  } else if (modo === undefined) {
    const ficheros = _listar(SRC).map((fichero) => ({
      fichero: relative(RAIZ, fichero),
      dependencias: _analizar(fichero),
    }));
    console.log(JSON.stringify({ ficheros }));
  } else {
    throw new Error(`Opción desconocida: ${modo}`);
  }
} catch (error) {
  console.error(error instanceof Error ? error.message : String(error));
  process.exitCode = 1;
}