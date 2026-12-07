// Prototipo, paso «generalizar»: ARX busca la generalización mínima del registro por paciente que cumple
// k-anonimato y dice qué filas suprime. No escribe la tabla generalizada: el paso de Python aplica los niveles
// elegidos (recodificación global) sobre la base, con las mismas jerarquías.
//
// Lo llama generalizar.py dentro de un contenedor eclipse-temurin:21-jdk:
//   java -cp libarx-3.9.2.jar:clases ArxGeneralizar <dir> <k> <supresion> <q0,q1,...>
// Entrada: <dir>/registro.csv (separador ';', columna «fila» + cuasi-identificadores) y <dir>/jerarquia_<q>.csv.
// Si el espacio de soluciones es demasiado grande para la búsqueda óptima, usa la heurística BEST_EFFORT_BOTTOM_UP.
// Salida (stdout, una línea JSON): niveles por cuasi-identificador, filas suprimidas (posiciones, no datos), riesgo
// antes y después (modelo del fiscal).
import java.io.File;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

import org.deidentifier.arx.ARXAnonymizer;
import org.deidentifier.arx.ARXConfiguration;
import org.deidentifier.arx.ARXLattice.ARXNode;
import org.deidentifier.arx.ARXResult;
import org.deidentifier.arx.AttributeType;
import org.deidentifier.arx.AttributeType.Hierarchy;
import org.deidentifier.arx.Data;
import org.deidentifier.arx.DataDefinition;
import org.deidentifier.arx.DataHandle;
import org.deidentifier.arx.aggregates.StatisticsEquivalenceClasses;
import org.deidentifier.arx.criteria.KAnonymity;
import org.deidentifier.arx.risk.RiskModelSampleRisks;
import org.deidentifier.arx.risk.RiskModelSampleUniqueness;

public class ArxGeneralizar {

    public static void main(String[] args) throws Exception {
        File dir = new File(args[0]);
        int k = Integer.parseInt(args[1]);
        double supresion = Double.parseDouble(args[2]);
        String[] cuasi = args[3].split(",");

        Data data = Data.create(new File(dir, "registro.csv"), StandardCharsets.UTF_8, ';');
        DataDefinition def = data.getDefinition();
        def.setAttributeType("fila", AttributeType.INSENSITIVE_ATTRIBUTE);
        for (String c : cuasi)
            def.setAttributeType(c, Hierarchy.create(new File(dir, "jerarquia_" + c + ".csv"), StandardCharsets.UTF_8, ';'));

        ARXConfiguration cfg = ARXConfiguration.create();
        cfg.addPrivacyModel(new KAnonymity(k));
        cfg.setSuppressionLimit(supresion);

        Map<String, Object> m = new LinkedHashMap<>();
        m.put("arx", ARXAnonymizer.VERSION);
        m.put("k", k);
        m.put("limite_supresion", supresion);
        m.put("filas", data.getHandle().getNumRows());
        m.put("riesgo_antes", riesgos(data.getHandle()));
        long t0 = System.nanoTime();
        ARXResult res;
        try {
            res = new ARXAnonymizer().anonymize(data, cfg);
            m.put("algoritmo", "OPTIMAL");
        } catch (IllegalArgumentException e) {
            // Espacio de soluciones demasiado grande para la búsqueda óptima: heurística de ARX con límite de tiempo.
            data.getHandle().release();
            cfg.setAlgorithm(ARXConfiguration.AnonymizationAlgorithm.BEST_EFFORT_BOTTOM_UP);
            cfg.setHeuristicSearchTimeLimit(60000);
            res = new ARXAnonymizer().anonymize(data, cfg);
            m.put("algoritmo", "BEST_EFFORT_BOTTOM_UP (60 s)");
        }
        m.put("segundos", (System.nanoTime() - t0) / 1e9);
        m.put("solucion_encontrada", res.isResultAvailable());
        if (res.isResultAvailable()) {
            ARXNode opt = res.getGlobalOptimum();
            Map<String, Integer> niveles = new LinkedHashMap<>();
            String[] qis = opt.getQuasiIdentifyingAttributes();
            int[] t = opt.getTransformation();
            for (int i = 0; i < qis.length; i++) niveles.put(qis[i], t[i]);
            m.put("niveles", niveles);
            m.put("perdida_informacion", opt.getHighestScore().toString());
            DataHandle out = res.getOutput(false);
            int col = out.getColumnIndexOf("fila");
            List<Object> sup = new ArrayList<>();
            for (int r = 0; r < out.getNumRows(); r++)
                if (out.isOutlier(r)) sup.add(Integer.parseInt(out.getValue(r, col)));
            m.put("suprimidas", sup);
            StatisticsEquivalenceClasses ec = out.getStatistics().getEquivalenceClassStatistics();
            m.put("clases_equivalencia", ec.getNumberOfEquivalenceClasses());
            m.put("clase_min", ec.getMinimalEquivalenceClassSize());
            m.put("riesgo_despues", riesgos(out));
        }
        System.out.println(json(m));
    }

    static Map<String, Object> riesgos(DataHandle h) {
        RiskModelSampleRisks r = h.getRiskEstimator().getSampleBasedReidentificationRisk();
        RiskModelSampleUniqueness u = h.getRiskEstimator().getSampleBasedUniquenessRisk();
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("riesgo_maximo", r.getHighestRisk());
        m.put("riesgo_promedio", r.getAverageRisk());
        m.put("fraccion_unicos", u.getFractionOfUniqueRecords());
        return m;
    }

    static String json(Object o) {
        if (o instanceof Map<?, ?> map) {
            StringBuilder b = new StringBuilder("{");
            boolean primero = true;
            for (Map.Entry<?, ?> e : map.entrySet()) {
                if (!primero) b.append(", ");
                primero = false;
                b.append('"').append(e.getKey()).append("\": ").append(json(e.getValue()));
            }
            return b.append('}').toString();
        }
        if (o instanceof List<?> l) {
            StringBuilder b = new StringBuilder("[");
            for (int i = 0; i < l.size(); i++) b.append(i > 0 ? ", " : "").append(json(l.get(i)));
            return b.append(']').toString();
        }
        if (o instanceof Number || o instanceof Boolean) return o.toString();
        return '"' + String.valueOf(o).replace("\\", "\\\\").replace("\"", "\\\"") + '"';
    }
}
