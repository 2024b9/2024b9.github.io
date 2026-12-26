---
title: Hadoop Configuration 加载 xml 格式字符串
date: 2021-05-12
summary: 用 ByteArrayInputStream 把 XML 字符串传给 Configuration.addResource()，读取 tensorflow.log.dir 的值。
---

```java
        String s =  "<?xml version=\"1.0\" encoding=\"UTF-8\" standalone=\"no\"?>" +
                "<configuration>\n" +
                "<property>" +
                "<name>tensorflow.log.dir</name>" +
                "<value>hdfs://data/log/dir</value>" +
                "<source>tf.xml</source>" +
                "</property>\n" +
                "</configuration>";

        Configuration configuration = new Configuration(false);
        InputStream inputStream = new ByteArrayInputStream(s.getBytes(StandardCharsets.UTF_8));
        configuration.addResource(inputStream);
        System.out.println(configuration.get("tensorflow.log.dir"));;
```
