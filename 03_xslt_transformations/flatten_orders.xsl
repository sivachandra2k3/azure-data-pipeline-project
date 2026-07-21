<?xml version="1.0" encoding="UTF-8"?>
<!--
  flatten_orders.xsl
  Purpose: Flatten nested Orders/Customer/Items XML into a tabular
           row-per-line-item structure, ready for Bronze ingestion.
  Output:  Pipe-delimited text (easy to load into ADLS/Bronze as-is,
           or swap the output method to xml for a flat <Rows> structure).
-->
<xsl:stylesheet version="1.0" xmlns:xsl="http://www.w3.org/1999/XSL/Transform">
  <xsl:output method="text" encoding="UTF-8"/>

  <xsl:template match="/Orders">
    <xsl:text>OrderID|CustomerID|CustomerName|Region|ProductID|Quantity|UnitPrice|OrderDate&#10;</xsl:text>
    <xsl:apply-templates select="Order"/>
  </xsl:template>

  <xsl:template match="Order">
    <xsl:variable name="orderId" select="OrderID"/>
    <xsl:variable name="custId" select="Customer/CustomerID"/>
    <xsl:variable name="custName" select="Customer/Name"/>
    <xsl:variable name="region" select="Customer/Region"/>
    <xsl:variable name="orderDate" select="OrderDate"/>

    <xsl:for-each select="Items/Item">
      <xsl:value-of select="$orderId"/><xsl:text>|</xsl:text>
      <xsl:value-of select="$custId"/><xsl:text>|</xsl:text>
      <xsl:value-of select="$custName"/><xsl:text>|</xsl:text>
      <xsl:value-of select="$region"/><xsl:text>|</xsl:text>
      <xsl:value-of select="ProductID"/><xsl:text>|</xsl:text>
      <xsl:value-of select="Quantity"/><xsl:text>|</xsl:text>
      <xsl:value-of select="UnitPrice"/><xsl:text>|</xsl:text>
      <xsl:value-of select="$orderDate"/><xsl:text>&#10;</xsl:text>
    </xsl:for-each>
  </xsl:template>

</xsl:stylesheet>
